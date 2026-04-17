"""Python benchmark manager node for automated navigation runs."""

import os
import random

import rclpy
from geometry_msgs.msg import PoseStamped, Twist
from rclpy.node import Node
from std_msgs.msg import Bool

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
        from social_nav_msgs.srv import SetReset

        self._set_reset_type = SetReset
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
        self.x_goals_ = list(
            self.declare_parameter("x_goals", [-9.6, -9.6]).value
        )
        self.y_goals_ = list(
            self.declare_parameter("y_goals", [-17.39, -17.39]).value
        )
        self.x_start_ = list(
            self.declare_parameter("x_start", [-10.0, -10.0]).value
        )
        self.y_start_ = list(
            self.declare_parameter("y_start", [-10.0, -10.0]).value
        )

        self.goal_has_reached_ = False
        self.waiting_for_response = False
        self.timer_count_ = 0.0
        self.n_run_ = 0

        self.pose_goal_pub_ = self.create_publisher(PoseStamped, "/goal_pose", 10)
        self.cmd_vel_pub_ = self.create_publisher(Twist, "cmd_vel", 10)
        self.goal_available_pub_ = self.create_publisher(
            Bool,
            "/goal_available",
            10,
        )
        self.pose_goal_msg_ = PoseStamped()

        self.client_ = self.create_client(self._set_reset_type, "save_metrics")

        self.goal_reached_sub_ = self.create_subscription(
            Bool,
            "/goal_reached",
            self.reached_callback,
            10,
        )

        self.reset_simulation()

        self.timer_ = self.create_timer(0.1, self.timer_callback)
        self.timer_start_ = self.get_clock().now().nanoseconds / 1e9

    def timer_callback(self):
        """Advance the benchmark state machine."""
        if self.waiting_for_response:
            self.publish_data(False)
            return

        current_time = self.get_clock().now().nanoseconds / 1e9
        self.timer_count_ = current_time - self.timer_start_

        if self.timer_count_ >= self.seconds_to_run_ or self.goal_has_reached_:
            self.publish_data(False)
            self.get_logger().warning("Reseting the Navigation system")

            if self.n_run_ > self.max_n_runs_:
                self._log_benchmark_finished()
                rclpy.shutdown()
                return

            if not self.client_.wait_for_service(timeout_sec=0.0):
                self.get_logger().warning(
                    "Waiting for 'save_metrics' service."
                )
                return

            request = self._set_reset_type.Request()
            request.data = True
            request.total_time = float(self.timer_count_)

            self.waiting_for_response = True

            future = self.client_.async_send_request(request)
            future.add_done_callback(self.on_response)
        else:
            self.publish_data(True)

    def on_response(self, future):
        """Handle the metrics service response and start the next run."""
        try:
            response = future.result()
        except Exception as exc:  # pragma: no cover - depends on ROS runtime
            self.get_logger().error(f"Failed to reset metrics state: {exc}")
            self.waiting_for_response = False
            return

        self.get_logger().info(response.message)

        self.reset_simulation()

        self.waiting_for_response = False
        self.goal_has_reached_ = False
        self.timer_count_ = 0.0
        self.timer_start_ = self.get_clock().now().nanoseconds / 1e9
        self.n_run_ += 1

    def publish_data(self, send_data):
        """Publish the active goal data and goal-availability flag."""
        answer = Bool()
        answer.data = send_data
        self.goal_available_pub_.publish(answer)

        if send_data:
            self.pose_goal_pub_.publish(self.pose_goal_msg_)

    def reset_simulation(self):
        """Choose a new start/goal pair and reset the robot in Gazebo."""
        start_index = random.randrange(len(self.x_start_))
        goal_index = start_index

        while goal_index == start_index:
            goal_index = random.randrange(len(self.x_start_))

        self.pose_goal_msg_.header.stamp = self.get_clock().now().to_msg()
        self.pose_goal_msg_.header.frame_id = "map"
        self.pose_goal_msg_.pose.position.x = float(self.x_goals_[goal_index])
        self.pose_goal_msg_.pose.position.y = float(self.y_goals_[goal_index])
        self.pose_goal_msg_.pose.position.z = 0.0
        self.pose_goal_msg_.pose.orientation.x = 0.0
        self.pose_goal_msg_.pose.orientation.y = 0.0
        self.pose_goal_msg_.pose.orientation.z = 0.0
        self.pose_goal_msg_.pose.orientation.w = 1.0

        request = self._pose_pb2.Pose()
        request.name = self.robot_
        request.position.x = float(self.x_start_[start_index])
        request.position.y = float(self.y_start_[start_index])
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
            self.get_logger().error(
                f"Failed to request Gazebo pose reset for {self.robot_}: {exc}"
            )
        else:
            if executed and response.data:
                self.get_logger().info(
                    f"Successfully moved {self.robot_} in Gazebo Sim"
                )
            else:
                self.get_logger().error(
                    f"Failed to move {self.robot_} in Gazebo Sim"
                )

        self.cmd_vel_pub_.publish(Twist())

    def reached_callback(self, msg):
        """Store whether the current goal has been reached."""
        self.goal_has_reached_ = msg.data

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
