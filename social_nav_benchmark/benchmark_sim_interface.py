"""Benchmark helper utilities for publishing goals and resetting the sim."""

import math
import os
import random

# Gazebo's generated protobuf bindings in this environment require the
# pure-Python protobuf implementation.
os.environ.setdefault("PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION", "python")


class BenchmarkPvt:
    """Owns the goal publishers and Gazebo reset logic for the benchmark."""

    def __init__(self, node):
        """Initialise the ROS publishers and Gazebo transport node."""
        try:
            from geometry_msgs.msg import Point, PoseStamped, Twist
            from gz.msgs10 import boolean_pb2, pose_pb2
            from gz.transport13 import Node as GzNode
            from rclpy.duration import Duration
            from sas_msgs.msg import SocialAffordanceSpace
            from std_msgs.msg import Bool
            from visualization_msgs.msg import Marker
        except ModuleNotFoundError as exc:
            raise ModuleNotFoundError(
                "BenchmarkPvt requires ROS message packages and Gazebo Python "
                "bindings to be available in the current environment."
            ) from exc

        self.node_ = node
        self._point_type = Point
        self._pose_stamped_type = PoseStamped
        self._twist_type = Twist
        self._bool_type = Bool
        self._marker_type = Marker
        self._social_affordance_space_type = SocialAffordanceSpace
        self._duration_type = Duration
        self._pose_pb2 = pose_pb2
        self._boolean_pb2 = boolean_pb2
        self.gz_node_ = GzNode()

        self.x_goals_ = []
        self.y_goals_ = []
        self.x_start_ = []
        self.y_start_ = []
        self.yaw_goals_ = []
        self.x_gr_goals_ = []
        self.y_gr_goals_ = []
        self.goal_width_ = 0.0
        self.goal_height_ = 0.0
        self.nav_stack_ = ""
        self.robot_ = ""

        self.pose_goal_pub_ = self.node_.create_publisher(
            self._pose_stamped_type,
            "/goal_pose",
            10,
        )
        self.visualize_goal_pose_pub_ = self.node_.create_publisher(
            self._marker_type,
            "/goal_pose_visualise",
            10,
        )
        self.gr_goal_pub_ = self.node_.create_publisher(
            self._social_affordance_space_type,
            "/goal_region",
            1,
        )
        self.visualize_goal_region_pub_ = self.node_.create_publisher(
            self._marker_type,
            "/goal_region_visualise",
            10,
        )
        self.cmd_vel_pub_ = self.node_.create_publisher(
            self._twist_type,
            "cmd_vel",
            10,
        )
        self.goal_available_pub_ = self.node_.create_publisher(
            self._bool_type,
            "/goal_available",
            10,
        )

        self.pose_goal_msg_ = self._pose_stamped_type()
        self.visualize_goal_region_ = self._marker_type()
        self.gr_goal_msg_ = self._social_affordance_space_type()

    def publish_data(self, send_data):
        """Publish the active goal data and goal-availability flag."""
        answer = self._bool_type()
        answer.data = send_data
        self.goal_available_pub_.publish(answer)

        if send_data:
            self.gr_goal_pub_.publish(self.gr_goal_msg_)
            self.pose_goal_pub_.publish(self.pose_goal_msg_)
            self.visualize_goal_region_pub_.publish(
                self.visualize_goal_region_
            )

    def reset_simulation(self):
        """Choose a new start/goal pair and reset the robot in Gazebo."""
        self._validate_configuration()

        start_index = random.randrange(len(self.x_start_))
        goal_index = start_index

        while goal_index == start_index:
            goal_index = random.randrange(len(self.x_start_))

        self._goal_region(
            self.x_gr_goals_[goal_index],
            self.y_gr_goals_[goal_index],
            self.yaw_goals_[goal_index],
        )
        self._goal_pose(
            self.x_goals_[goal_index],
            self.y_goals_[goal_index],
        )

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
            self.node_.get_logger().error(
                f"Failed to request Gazebo pose reset for {self.robot_}: {exc}"
            )
        else:
            if executed and response.data:
                self.node_.get_logger().info(
                    f"Successfully moved {self.robot_} in Gazebo Sim"
                )
            else:
                self.node_.get_logger().error(
                    f"Failed to move {self.robot_} in Gazebo Sim"
                )

        cmd_vel_msg = self._twist_type()
        self.cmd_vel_pub_.publish(cmd_vel_msg)

    def _goal_pose(self, x_goal, y_goal):
        """Build the pose goal message."""
        self.pose_goal_msg_.header.stamp = (
            self.node_.get_clock().now().to_msg()
        )
        self.pose_goal_msg_.header.frame_id = "map"

        self.pose_goal_msg_.pose.position.x = float(x_goal)
        self.pose_goal_msg_.pose.position.y = float(y_goal)
        self.pose_goal_msg_.pose.position.z = 0.0

        self.pose_goal_msg_.pose.orientation.x = 0.0
        self.pose_goal_msg_.pose.orientation.y = 0.0
        self.pose_goal_msg_.pose.orientation.z = 0.0
        self.pose_goal_msg_.pose.orientation.w = 1.0

    def _goal_region(self, x_goal, y_goal, yaw_goal):
        """Build the goal-region polygon and its visualisation marker."""
        now = self.node_.get_clock().now().to_msg()

        self.visualize_goal_region_ = self._marker_type()
        self.visualize_goal_region_.ns = "goal_region"
        self.visualize_goal_region_.id = 0
        self.visualize_goal_region_.header.frame_id = "map"
        self.visualize_goal_region_.header.stamp = now
        self.visualize_goal_region_.type = self._marker_type.LINE_STRIP
        self.visualize_goal_region_.action = self._marker_type.ADD
        self.visualize_goal_region_.pose.orientation.w = 1.0
        self.visualize_goal_region_.scale.x = 0.05
        self.visualize_goal_region_.color.r = 0.0
        self.visualize_goal_region_.color.g = 1.0
        self.visualize_goal_region_.color.b = 0.0
        self.visualize_goal_region_.color.a = 1.0
        self.visualize_goal_region_.lifetime = self._duration_type(
            seconds=0.0
        ).to_msg()
        self.visualize_goal_region_.points = []

        self.gr_goal_msg_ = self._social_affordance_space_type()
        self.gr_goal_msg_.header.stamp = now
        self.gr_goal_msg_.header.frame_id = "map"
        self.gr_goal_msg_.pose.x = float(x_goal)
        self.gr_goal_msg_.pose.y = float(y_goal)
        self.gr_goal_msg_.pose.theta = float(yaw_goal)
        self.gr_goal_msg_.vertices = []

        point_a = self._point_type()
        point_a.x = (
            x_goal + (self.goal_width_ / 2.0) * math.sin(yaw_goal)
        )
        point_a.y = y_goal - (self.goal_width_ / 2.0) * math.cos(yaw_goal)
        self._append_region_point(point_a)

        point_b = self._point_type()
        point_b.x = x_goal - (self.goal_width_ / 2.0) * math.sin(yaw_goal)
        point_b.y = y_goal + (self.goal_width_ / 2.0) * math.cos(yaw_goal)
        self._append_region_point(point_b)

        goal_width_2 = (self.goal_width_ * 4.0) / self.goal_height_

        point_d = self._point_type()
        point_d.x = (
            x_goal + self.goal_height_ * math.cos(yaw_goal)
            - (goal_width_2 / 2.0) * math.sin(yaw_goal)
        )
        point_d.y = (
            y_goal + self.goal_height_ * math.sin(yaw_goal)
            + (goal_width_2 / 2.0) * math.cos(yaw_goal)
        )
        self._append_region_point(point_d)

        point_c = self._point_type()
        point_c.x = (
            x_goal + self.goal_height_ * math.cos(yaw_goal)
            + (goal_width_2 / 2.0) * math.sin(yaw_goal)
        )
        point_c.y = (
            y_goal + self.goal_height_ * math.sin(yaw_goal)
            - (goal_width_2 / 2.0) * math.cos(yaw_goal)
        )
        self._append_region_point(point_c)
        self.visualize_goal_region_.points.append(point_a)

    def _append_region_point(self, point):
        """Store a point in both the goal message and the marker."""
        point.z = 0.0
        self.gr_goal_msg_.vertices.append(point)
        self.visualize_goal_region_.points.append(point)

    def _validate_configuration(self):
        """Validate that the benchmark arrays are populated consistently."""
        expected_length = len(self.x_start_)
        vector_lengths = {
            "x_start": len(self.x_start_),
            "y_start": len(self.y_start_),
            "x_goals": len(self.x_goals_),
            "y_goals": len(self.y_goals_),
            "x_gr_goals": len(self.x_gr_goals_),
            "y_gr_goals": len(self.y_gr_goals_),
            "yaw_goals": len(self.yaw_goals_),
        }

        if expected_length < 2:
            raise ValueError("At least two benchmark poses are required.")

        invalid_vectors = [
            f"{name}={length}"
            for name, length in vector_lengths.items()
            if length != expected_length
        ]
        if invalid_vectors:
            raise ValueError(
                "Benchmark vectors must all have the same length. "
                + ", ".join(invalid_vectors)
            )

        if self.goal_height_ == 0.0:
            raise ValueError("goal_height must be non-zero.")
