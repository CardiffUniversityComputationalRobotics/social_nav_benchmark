# precomputing of version and start goal

import random
import os
import time
import yaml
import rclpy
from rclpy.node import Node
from rclpy.parameter import Parameter
from std_msgs.msg import String, Bool
from builtin_interfaces.msg import Time

import rclpy
from rclpy.node import Node
import launch
import launch.actions
import launch_ros.actions
from launch import LaunchService
import threading
import time
from launch import LaunchDescription
from launch_ros.substitutions import FindPackageShare
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument
from launch_ros.actions import Node
from launch.substitutions import LaunchConfiguration


# ! configurations of robot and visualization
# ==========================================
gazebo_gui = False
rviz_gui = True
robot = "reachy"
# ==========================================

versions_list = ["bookstore", "small_warehouse", "small_house", "office"]

versions_list = ["small_house"]

version_choice = random.choice(versions_list)

start_position = []
goal_position = []

# positions from each scenario
bookstore_positions = [[-2.42, 4.8], [-6.6, -0.9], [5.39, 1.41], [4.19, -5.9]]
small_warehouse_positions = [
    [0.9, 7.09],
    [-3.32, 8.55],
    [-3.47, -8.69],
    [1.47, -8.55],
    [6.0, 2.09],
]
small_house_positions = [
    [7.36, -2.11],
    [-0.29, 2.71],
    [-7.82, 0.0],
    [-8.1, -2.86],
    [-1.66, -3.89],
]
office_positions = [
    [17.23, 14.7],
    [0.0, 1.94],
    [19.65, 4.32],
    [-19.78, 21.57],
    [6.67, 10.79],
]

if version_choice == "bookstore":
    start_position = random.choice(bookstore_positions)
    bookstore_positions.remove(start_position)
    goal_position = random.choice(bookstore_positions)
elif version_choice == "small_warehouse":
    start_position = random.choice(small_warehouse_positions)
    small_warehouse_positions.remove(start_position)
    goal_position = random.choice(small_warehouse_positions)
elif version_choice == "small_house":
    start_position = random.choice(small_house_positions)
    small_house_positions.remove(start_position)
    goal_position = random.choice(small_house_positions)
elif version_choice == "office":
    start_position = random.choice(office_positions)
    office_positions.remove(start_position)
    goal_position = random.choice(office_positions)


rclpy.init()

social_nav_benchmark_dir = FindPackageShare(package="social_nav_benchmark").find(
    "social_nav_benchmark"
)

launch_test = IncludeLaunchDescription(
    PythonLaunchDescriptionSource(
        [social_nav_benchmark_dir, "/launch/", "smf_nav_stack_test.launch.py"]
    ),
    launch_arguments={
        "version": version_choice,
        "x_pose": start_position[0],
        "y_pose": start_position[1],
        "x_goal": goal_position[0],
        "y_goal": goal_position[0],
        "rviz_gui": rviz_gui,
        "gazebo_gui": gazebo_gui,
    }.items(),
)

# launch_cmd = f"ros2 launch {launch_file} version:={version_choice} x_pos:={start_position[0]} y_pos:={start_position[1]} x_goal:={goal_position[0]} y_goal:={goal_position[1]} robot:={robot} rviz_gui:={rviz_gui} gazebo_gui:={gazebo_gui}"


self.declare_parameter("max_test_time", 400)
self.goal_reached = False

# Subscriber for goal reached
self.subscriber = self.create_subscription(
    Bool, "/goal_reached", self.goal_reached_callback, 1
)

# Parameters
self.max_test_time = (
    self.get_parameter("max_test_time").get_parameter_value().integer_value
)

self.timer = self.create_timer(1, self.check_callback)

self.current_time = 0


def goal_reached_callback(self, msg):
    if msg.data:
        self.goal_reached = True


def check_callback(self):
    self.get_logger().warning("checking")
    if self.current_time < self.max_test_time and not self.goal_reached:
        time.sleep(1)
        self.current_time += 1
    else:
        self.get_logger().warning("DESTROYING EVERYTHING")
        rclpy.shutdown()
        os.system("ros2 lifecycle set /smf_nav_stack shutdown")


def main(args=None):
    rclpy.init(args=args)
    node = NavStackLauncher()
    node.run_launch()
    rclpy.spin(node)
    rclpy.shutdown()


if __name__ == "__main__":
    main()
