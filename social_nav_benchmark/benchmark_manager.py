"""Python benchmark manager node for automated navigation runs."""

import os
import random
import yaml

import rclpy
from geometry_msgs.msg import PoseStamped, Twist, TwistStamped
from rclpy.node import Node
from ros_gz_interfaces.msg import Entity
from ros_gz_interfaces.srv import SetEntityPose
from std_msgs.msg import Bool


class CmdVelPublisher:
    """publish(Twist) sends TwistStamped, except on Humble where it sends plain Twist.

    Jazzy's ros_gz bridges, ros2_control and Nav2 expect stamped velocity commands.
    """

    def __init__(self, node, topic, qos):
        self._node = node
        self._stamped = os.environ.get("ROS_DISTRO") != "humble"
        msg_type = TwistStamped if self._stamped else Twist
        self._pub = node.create_publisher(msg_type, topic, qos)

    def publish(self, twist):
        if self._stamped:
            msg = TwistStamped()
            msg.header.stamp = self._node.get_clock().now().to_msg()
            msg.twist = twist
            twist = msg
        self._pub.publish(twist)


class Benchmark(Node):
    """Run repeated benchmark trials and coordinate resets between runs."""

    def __init__(self):
        """Initialise the benchmark manager node."""
        super().__init__("benchmark_manager_node")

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
        self.stop_motion_topic_ = str(
            self.declare_parameter("stop_motion_topic", "/stop_motion").value
        )
        self.erase_map_topic_ = str(
            self.declare_parameter(
                "erase_map_topic",
                "/smf_move_base_mapper/erase_map",
            ).value
        )
        self.goal_publish_delay_ = float(
            self.declare_parameter("goal_publish_delay", 10.0).value
        )
        self.reset_retry_period_ = float(
            self.declare_parameter("reset_retry_period", 5.0).value
        )
        self.respawn_delay_after_goal_ = float(
            self.declare_parameter("respawn_delay_after_goal", 0.5).value
        )
        self.erase_map_delay_after_respawn_ = float(
            self.declare_parameter(
                "erase_map_delay_after_respawn",
                0.5,
            ).value
        )
        self.respawn_service_name_ = str(
            self.declare_parameter(
                "respawn_service_name",
                "/respawn_robot",
            ).value
        )
        self.respawn_request_timeout_ = float(
            self.declare_parameter("respawn_request_timeout", 2.0).value
        )
        self.positions_ = self._load_scenario_positions()

        self.goal_has_reached_ = False
        self.goal_sent_ = False
        self.reset_pending_ = True
        self.timer_count_ = 0.0
        self.n_run_ = 0
        self.goal_publish_time_ = 0.0
        self.next_reset_attempt_time_ = 0.0
        self.map_erase_pending_ = False
        self.map_erase_time_ = 0.0
        self.waiting_for_respawn_service_ = False
        self.respawn_future_ = None
        self.respawn_request_time_ = 0.0
        self.timer_start_ = 0.0
        self.current_start_x_ = 0.0
        self.current_start_y_ = 0.0
        self.current_goal_x_ = 0.0
        self.current_goal_y_ = 0.0

        self.pose_goal_pub_ = self.create_publisher(
            PoseStamped,
            "/goal_pose",
            10,
        )
        self.cmd_vel_pub_ = CmdVelPublisher(self, "cmd_vel", 10)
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
        self.stop_motion_pub_ = self.create_publisher(
            Bool,
            self.stop_motion_topic_,
            10,
        )
        self.erase_map_pub_ = self.create_publisher(
            Bool,
            self.erase_map_topic_,
            10,
        )
        self.pose_goal_msg_ = PoseStamped()
        self.respawn_client_ = self.create_client(
            SetEntityPose,
            self.respawn_service_name_,
        )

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
            if self.map_erase_pending_:
                if current_time >= self.map_erase_time_:
                    self._finish_successful_reset(current_time)
                    self.reset_pending_ = False
                    self.map_erase_pending_ = False
                    self.waiting_for_respawn_service_ = False
                    self.get_logger().info(
                        "Map erase requested. Benchmark manager is "
                        "waiting to publish the next goal."
                    )
                return

            if self.respawn_future_ is not None:
                if self._handle_respawn_response(current_time):
                    self.map_erase_pending_ = True
                    self.map_erase_time_ = (
                        current_time + self.erase_map_delay_after_respawn_
                    )
                    self.next_reset_attempt_time_ = 0.0
                    self.waiting_for_respawn_service_ = False
                    self.get_logger().info(
                        "Respawn service completed. Waiting "
                        f"{self.erase_map_delay_after_respawn_:.1f} seconds "
                        "before erasing the map."
                    )
                return

            if current_time < self.next_reset_attempt_time_:
                return

            if self._send_respawn_request(current_time):
                self.waiting_for_respawn_service_ = False
            else:
                self.next_reset_attempt_time_ = (
                    current_time + self.reset_retry_period_
                )
                if not self.waiting_for_respawn_service_:
                    self.waiting_for_respawn_service_ = True
                    self.get_logger().info(
                        "Waiting for respawn service "
                        f"{self.respawn_service_name_} before relocating "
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
            self.finish_run(current_time)
        # else:
        #     self.publish_goal_available(True)

    def publish_goal_available(self, send_data):
        """Publish the goal-availability flag for the current run."""
        answer = Bool()
        answer.data = send_data
        self.goal_available_pub_.publish(answer)

    def publish_stop_motion(self, stop_motion):
        """Publish whether the navigation system should stop moving."""
        stop_motion_msg = Bool()
        stop_motion_msg.data = stop_motion
        self.stop_motion_pub_.publish(stop_motion_msg)

    def publish_erase_map(self):
        """Publish a request for the mapper to erase its current map."""
        erase_map_msg = Bool()
        erase_map_msg.data = True
        self.erase_map_pub_.publish(erase_map_msg)

    def publish_goal(self):
        """Publish the prepared goal pose after the reset delay."""
        self.publish_stop_motion(False)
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

        self.current_start_x_, self.current_start_y_ = self.positions_[
            start_index
        ]
        self.current_goal_x_, self.current_goal_y_ = self.positions_[
            goal_index
        ]
        self.pose_goal_msg_.header.frame_id = "map"
        self.pose_goal_msg_.pose.position.x = self.current_goal_x_
        self.pose_goal_msg_.pose.position.y = self.current_goal_y_
        self.pose_goal_msg_.pose.position.z = 0.0
        self.pose_goal_msg_.pose.orientation.x = 0.0
        self.pose_goal_msg_.pose.orientation.y = 0.0
        self.pose_goal_msg_.pose.orientation.z = 0.0
        self.pose_goal_msg_.pose.orientation.w = 1.0

    def _send_respawn_request(self, current_time):
        """Send an asynchronous request to respawn the robot at a new pose."""
        if not self.respawn_client_.wait_for_service(timeout_sec=0.0):
            return False

        self._prepare_next_run()

        request = SetEntityPose.Request()
        request.entity.name = self.robot_
        request.entity.type = Entity.MODEL
        request.pose.position.x = self.current_start_x_
        request.pose.position.y = self.current_start_y_
        request.pose.position.z = 0.1
        request.pose.orientation.x = 0.0
        request.pose.orientation.y = 0.0
        request.pose.orientation.z = 1.0
        request.pose.orientation.w = 0.0

        self.respawn_future_ = self.respawn_client_.call_async(request)
        self.respawn_request_time_ = current_time
        self.get_logger().info(
            "Requested respawn for "
            f"{self.robot_} at "
            f"({self.current_start_x_:.2f}, {self.current_start_y_:.2f}) "
            f"through {self.respawn_service_name_}."
        )
        return True

    def _handle_respawn_response(self, current_time):
        """Process the pending respawn service response when it arrives."""
        if not self.respawn_future_.done():
            if (
                current_time - self.respawn_request_time_
                >= self.respawn_request_timeout_
            ):
                self.get_logger().warning(
                    "Timed out waiting for respawn service "
                    f"{self.respawn_service_name_}."
                )
                self.respawn_future_ = None
                self.next_reset_attempt_time_ = (
                    current_time + self.reset_retry_period_
                )
            return False

        try:
            response = self.respawn_future_.result()
        except Exception as exc:  # pragma: no cover
            self.get_logger().warning(
                f"Respawn service request for {self.robot_} failed: {exc}"
            )
            self.respawn_future_ = None
            self.next_reset_attempt_time_ = (
                current_time + self.reset_retry_period_
            )
            return False

        self.respawn_future_ = None
        if not response.success:
            self.get_logger().warning(
                f"Respawn service {self.respawn_service_name_} rejected "
                f"the request for {self.robot_}."
            )
            self.next_reset_attempt_time_ = (
                current_time + self.reset_retry_period_
            )
            return False

        return True

    def _finish_successful_reset(self, current_time):
        """Erase the map and schedule the next goal after a respawn."""
        self.cmd_vel_pub_.publish(Twist())
        self.publish_erase_map()
        self.goal_has_reached_ = False
        self.goal_sent_ = False
        self.timer_count_ = 0.0
        self.next_reset_attempt_time_ = 0.0
        self.goal_publish_time_ = current_time + self.goal_publish_delay_
        self.publish_goal_available(False)
        self.get_logger().info(
            "Erase-map request sent after respawning robot at "
            f"({self.current_start_x_:.2f}, {self.current_start_y_:.2f}) "
            "and prepared next goal "
            f"({self.current_goal_x_:.2f}, {self.current_goal_y_:.2f})"
        )

    def goal_reached_callback(self, msg):
        """Mark a successful goal message as completing the run."""
        if not self.goal_sent_ or not msg.data:
            return

        self.goal_has_reached_ = True

    def finish_run(self, current_time):
        """Save metrics for the finished run and advance the benchmark."""
        self.publish_goal_available(False)
        self.publish_stop_motion(True)
        self.get_logger().warning("Resetting the navigation system")

        save_metrics_msg = Bool()
        save_metrics_msg.data = True
        self.save_metrics_pub_.publish(save_metrics_msg)

        self.n_run_ += 1
        if self.n_run_ >= self.max_n_runs_:
            self._log_benchmark_finished()
            rclpy.shutdown()
            return

        self.publish_erase_map()
        self.reset_pending_ = True
        self.map_erase_pending_ = False
        self.next_reset_attempt_time_ = (
            current_time + self.respawn_delay_after_goal_
        )
        self.get_logger().info(
            "Erase-map request sent before relocation. Waiting "
            f"{self.respawn_delay_after_goal_:.1f} seconds before "
            "relocating the robot."
        )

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
            f"Loaded {len(parsed_positions)} poses from "
            f"{self.scenario_pose_file_}"
        )
        return parsed_positions

    def _log_benchmark_finished(self):
        """Print benchmark completion banner."""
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
