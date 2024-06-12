# precomputing of version and start goal

import random
import os
import time
import yaml
import rclpy
from rclpy.node import Node
from rclpy.parameter import Parameter
from std_msgs.msg import String
from builtin_interfaces.msg import Time
from some_msgs_pkg.msg import Goto2DActionResult

# ! configurations of robot and visualization
# ==========================================
gazebo_gui = False
rviz_gui = False
robot = "stretch"
# ==========================================

versions_list = ["bookstore", "small_warehouse", "small_house", "office"]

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
    [-7.82, 0],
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


class NavStackLauncher(Node):
    def __init__(self):
        super().__init__("nav_stack_launcher")
        self.declare_parameter("max_test_time", 400)
        self.goal_reached = False

        # Subscriber for goal reached
        self.subscriber = self.create_subscription(
            Goto2DActionResult, "/smf_goto_action/result", self.goal_reached_callback, 1
        )

        # Parameters
        self.max_test_time = (
            self.get_parameter("max_test_time").get_parameter_value().integer_value
        )

    def goal_reached_callback(self, msg):
        if msg.result.success:
            self.goal_reached = True

    def run_launch(self):
        launch_file = os.path.join(
            os.getenv("ROS_PACKAGE_PATH"),
            "social_nav_benchmark",
            "launch",
            "smf_nav_stack",
            "smf_nav_stack_test.launch",
        )

        launch_cmd = f"ros2 launch {launch_file} version:={version_choice} x_pos:={start_position[0]} y_pos:={start_position[1]} x_goal:={goal_position[0]} y_goal:={goal_position[1]} robot:={robot} rviz_gui:={rviz_gui} gazebo_gui:={gazebo_gui}"
        os.system(launch_cmd)

        current_time = 0
        while current_time < self.max_test_time and not self.goal_reached:
            time.sleep(1)
            current_time += 1

        os.system("ros2 lifecycle set /smf_nav_stack shutdown")


def main(args=None):
    rclpy.init(args=args)
    node = NavStackLauncher()
    node.run_launch()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
