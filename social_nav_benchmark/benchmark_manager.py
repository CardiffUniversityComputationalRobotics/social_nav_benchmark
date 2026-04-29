"""Python benchmark manager node for automated navigation runs."""

import os
import random
import yaml

import rclpy
from geometry_msgs.msg import PoseStamped, Twist
from rclpy.node import Node
from std_msgs.msg import Bool
import time
# Gazebo's generated protobuf bindings in this environment require the
# pure-Python protobuf implementation.
os.environ.setdefault("PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION", "python")


class Benchmark(Node):
    """Run repeated benchmark trials and coordinate resets between runs."""

    def __init__(self):
        """Initialise the benchmark manager node."""
        super().__init__("benchmark_manager_node")

        from gz.msgs10 import boolean_pb2, pose_pb2
        from gz.transport13 import Node as GzNode

        self._pose_pb2 = pose_pb2
        self._boolean_pb2 = boolean_pb2
        self.gz_node_ = GzNode()

        self.seconds_to_run_ = float(
            self.declare_parameter("max_run_time", 600.0).value
        )
        self.max_n_runs_ = int(self.declare_parameter("max_n_runs", 150).value)
        self.robot_ = str(
            self.declare_parameter("robot", "stretch").value
        )
        self.scenario_pose_file_ = str(
            self.declare_parameter("scenario_pose_file", "").value
        )
        self.goal_reached_topic_ = str(
            self.declare_parameter("goal_reached_topic", "/goal_reached").value
        )
        self.goal_publish_delay_ = float(
            self.declare_parameter("goal_publish_delay", 20.0).value
        )
        self.reset_retry_period_ = float(
            self.declare_parameter("reset_retry_period", 5.0).value
        )
        self.positions_ = self._load_scenario_positions()

        self.goal_has_reached_ = False
        self.goal_sent_ = False
        self.reset_pending_ = True
        self.timer_count_ = 0.0
        self.n_run_ = 0
        self.goal_publish_time_ = 0.0
        self.next_reset_attempt_time_ = 0.0
        self.waiting_for_gazebo_ = False
        self.timer_start_ = 0.0
        self.current_start_x_ = 0.0
        self.current_start_y_ = 0.0
        self.current_goal_x_ = 0.0
        self.current_goal_y_ = 0.0

        self.pose_goal_pub_ = self.create_publisher(PoseStamped, "/goal_pose", 10)
        self.cmd_vel_pub_ = self.create_publisher(Twist, "cmd_vel", 10)
        self.goal_available_pub_ = self.create_publisher(
            Bool,
            "/goal_available",
            10,
        )
        self.save_metrics_pub_ = self.create_publisher(
            Bool,
            "/save_metrics",
            10,
        )
        self.pose_goal_msg_ = PoseStamped()

        self.goal_reached_sub_ = self.create_subscription(
            Bool,
            self.goal_reached_topic_,
            self.goal_reached_callback,
            10,
        )

        self.timer_ = self.create_timer(0.1, self.timer_callback)

    def timer_callback(self):
        """Advance the benchmark state machine."""
        current_time = self.get_clock().now().nanoseconds / 1e9

        if self.reset_pending_:
            self.publish_goal_available(False)
            if current_time < self.next_reset_attempt_time_:
                return

            if self.reset_simulation():
                self.reset_pending_ = False
                self.waiting_for_gazebo_ = False
                self.get_logger().info(
                    "Gazebo is ready. Benchmark manager is starting the run."
                )
            else:
                self.next_reset_attempt_time_ = current_time + self.reset_retry_period_
                if not self.waiting_for_gazebo_:
                    self.waiting_for_gazebo_ = True
                    self.get_logger().info(
                        "Waiting for Gazebo to finish starting before relocating "
                        f"{self.robot_}."
                    )
            return

        if not self.goal_sent_:
            self.publish_goal_available(False)
            if current_time >= self.goal_publish_time_:
                self.publish_goal()
                self.goal_sent_ = True
                self.timer_start_ = current_time
            return

        self.timer_count_ = current_time - self.timer_start_

        if self.timer_count_ >= self.seconds_to_run_ or self.goal_has_reached_:
            self.finish_run()
        else:
            self.publish_goal_available(True)

    def publish_goal_available(self, send_data):
        """Publish the goal-availability flag for the current run."""
        answer = Bool()
        answer.data = send_data
        self.goal_available_pub_.publish(answer)

    def publish_goal(self):
        """Publish the prepared goal pose after the reset delay."""
        self.pose_goal_msg_.header.stamp = self.get_clock().now().to_msg()
        self.pose_goal_pub_.publish(self.pose_goal_msg_)
        self.publish_goal_available(True)
        self.get_logger().info(
            "Published goal pose "
            f"({self.current_goal_x_:.2f}, {self.current_goal_y_:.2f})"
        )

    def _prepare_next_run(self):
        """Choose a new start/goal pair and prepare the next run."""
        start_index = random.randrange(len(self.positions_))
        goal_index = start_index

        while goal_index == start_index:
            goal_index = random.randrange(len(self.positions_))

        self.current_start_x_, self.current_start_y_ = self.positions_[start_index]
        self.current_goal_x_, self.current_goal_y_ = self.positions_[goal_index]
        self.pose_goal_msg_.header.frame_id = "map"
        self.pose_goal_msg_.pose.position.x = self.current_goal_x_
        self.pose_goal_msg_.pose.position.y = self.current_goal_y_
        self.pose_goal_msg_.pose.position.z = 0.0
        self.pose_goal_msg_.pose.orientation.x = 0.0
        self.pose_goal_msg_.pose.orientation.y = 0.0
        self.pose_goal_msg_.pose.orientation.z = 0.0
        self.pose_goal_msg_.pose.orientation.w = 1.0

    def reset_simulation(self):
        """Reset the robot in Gazebo and prepare the next benchmark run."""
        time.sleep(10)
        self._prepare_next_run()

        request = self._pose_pb2.Pose()
        request.name = self.robot_
        request.position.x = self.current_start_x_
        request.position.y = self.current_start_y_
        request.position.z = 0.1
        request.orientation.x = 0.0
        request.orientation.y = 0.0
        request.orientation.z = 1.0
        request.orientation.w = 0.0

        try:
            executed, response = self.gz_node_.request(
                "/world/default/set_pose",
                request,
                self._pose_pb2.Pose,
                self._boolean_pb2.Boolean,
                1000,
            )
        except Exception as exc:  # pragma: no cover
            self.get_logger().warning(
                f"Failed to request Gazebo pose reset for {self.robot_}: {exc}"
            )
            return False
        else:
            if not executed or not response.data:
                return False

            self.get_logger().info(
                f"Successfully moved {self.robot_} in Gazebo Sim"
            )

        self.cmd_vel_pub_.publish(Twist())
        self.goal_has_reached_ = False
        self.goal_sent_ = False
        self.timer_count_ = 0.0
        self.next_reset_attempt_time_ = 0.0
        self.goal_publish_time_ = (
            self.get_clock().now().nanoseconds / 1e9
        ) + self.goal_publish_delay_
        self.publish_goal_available(False)
        self.get_logger().info(
            "Relocated robot to "
            f"({self.current_start_x_:.2f}, {self.current_start_y_:.2f}) "
            "and prepared next goal "
            f"({self.current_goal_x_:.2f}, {self.current_goal_y_:.2f})"
        )
        return True

    def goal_reached_callback(self, msg):
        """Mark the run as complete when the goal-reached topic reports success."""
        if not self.goal_sent_ or not msg.data:
            return

        self.goal_has_reached_ = True

    def finish_run(self):
        """Save metrics for the finished run and advance the benchmark."""
        self.publish_goal_available(False)
        self.get_logger().warning("Reseting the Navigation system")

        save_metrics_msg = Bool()
        save_metrics_msg.data = True
        self.save_metrics_pub_.publish(save_metrics_msg)

        self.n_run_ += 1
        if self.n_run_ >= self.max_n_runs_:
            self._log_benchmark_finished()
            rclpy.shutdown()
            return

        self.reset_pending_ = True

    def _load_scenario_positions(self):
        """Load benchmark poses from the selected scenario YAML file."""
        if not self.scenario_pose_file_:
            raise ValueError("scenario_pose_file parameter must be set.")

        with open(self.scenario_pose_file_, "r", encoding="utf-8") as stream:
            scenario_data = yaml.safe_load(stream) or {}

        positions = scenario_data.get("positions", [])
        if len(positions) < 2:
            raise ValueError(
                "Scenario pose file must define at least two positions."
            )

        parsed_positions = []
        for index, position in enumerate(positions):
            if not isinstance(position, list) or len(position) < 2:
                raise ValueError(
                    "Each scenario position must be a two-value list. "
                    f"Invalid entry at index {index}: {position}"
                )
            parsed_positions.append((float(position[0]), float(position[1])))

        self.get_logger().info(
            f"Loaded {len(parsed_positions)} poses from {self.scenario_pose_file_}"
        )
        return parsed_positions

    def _log_benchmark_finished(self):
        """Print the same completion banner as the C++ implementation."""
        self.get_logger().warning("------------------------------------------")
        self.get_logger().warning("--------Benchmark has finished------------")
        self.get_logger().warning("------------------------------------------")
        self.get_logger().warning(" ")
        self.get_logger().warning("All tests have successfully been completed")
        self.get_logger().warning(" ")
        self.get_logger().warning("------------------------------------------")
        self.get_logger().warning("------------------------------------------")


def main(args=None):
    """Run the benchmark manager node."""
    rclpy.init(args=args)
    node = Benchmark()

    try:
        rclpy.spin(node)
    finally:
        if rclpy.ok():
            rclpy.shutdown()
