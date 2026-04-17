"""Python benchmark manager node for automated navigation runs."""

import math
import os
import random

import rclpy
from geometry_msgs.msg import PoseStamped, Twist
from nav_msgs.msg import Odometry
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
        self.odom_topic_ = str(
            self.declare_parameter("odom_topic", "/odom").value
        )
        self.goal_tolerance_ = float(
            self.declare_parameter("goal_tolerance", 0.5).value
        )

        self.goal_has_reached_ = False
        self.goal_pose_ready_ = False
        self.timer_count_ = 0.0
        self.n_run_ = 0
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

        self.odom_sub_ = self.create_subscription(
            Odometry,
            self.odom_topic_,
            self.odom_callback,
            10,
        )

        self.reset_simulation()

        self.timer_ = self.create_timer(0.1, self.timer_callback)
        self.timer_start_ = self.get_clock().now().nanoseconds / 1e9

    def timer_callback(self):
        """Advance the benchmark state machine."""
        current_time = self.get_clock().now().nanoseconds / 1e9
        self.timer_count_ = current_time - self.timer_start_

        if self.timer_count_ >= self.seconds_to_run_ or self.goal_has_reached_:
            self.publish_data(False)
            self.get_logger().warning("Reseting the Navigation system")

            if self.n_run_ > self.max_n_runs_:
                self._log_benchmark_finished()
                rclpy.shutdown()
                return

            save_metrics_msg = Bool()
            save_metrics_msg.data = True
            self.save_metrics_pub_.publish(save_metrics_msg)

            self.reset_simulation()

            self.goal_has_reached_ = False
            self.timer_count_ = 0.0
            self.timer_start_ = self.get_clock().now().nanoseconds / 1e9
            self.n_run_ += 1
        else:
            self.publish_data(True)

    def publish_data(self, send_data):
        """Publish the active goal data and goal-availability flag."""
        answer = Bool()
        answer.data = send_data
        self.goal_available_pub_.publish(answer)

        if send_data:
            self.pose_goal_pub_.publish(self.pose_goal_msg_)

    def reset_simulation(self):
        """Choose a new start/goal pair and reset the robot in Gazebo."""
        self.goal_pose_ready_ = False
        start_index = random.randrange(len(self.x_start_))
        goal_index = start_index

        while goal_index == start_index:
            goal_index = random.randrange(len(self.x_start_))

        self.current_goal_x_ = float(self.x_goals_[goal_index])
        self.current_goal_y_ = float(self.y_goals_[goal_index])
        self.pose_goal_msg_.header.stamp = self.get_clock().now().to_msg()
        self.pose_goal_msg_.header.frame_id = "map"
        self.pose_goal_msg_.pose.position.x = self.current_goal_x_
        self.pose_goal_msg_.pose.position.y = self.current_goal_y_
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
        self.goal_pose_ready_ = True

    def odom_callback(self, msg):
        """Mark the goal as reached when odometry enters the goal region."""
        if not self.goal_pose_ready_ or self.goal_has_reached_:
            return

        robot_x = msg.pose.pose.position.x
        robot_y = msg.pose.pose.position.y
        goal_distance = math.hypot(
            robot_x - self.current_goal_x_,
            robot_y - self.current_goal_y_,
        )

        if goal_distance <= self.goal_tolerance_:
            self.goal_has_reached_ = True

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
