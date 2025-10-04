import threading
from launch import LaunchService
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
import rclpy
import random
from std_msgs.msg import Bool
from launch_ros.substitutions import FindPackageShare
from launch.actions import IncludeLaunchDescription
from rosgraph_msgs.msg import Clock
import sys
from rclpy.qos import QoSProfile

# ! configurations of robot and visualization
# ==========================================
gazebo_gui = False
rviz_gui = True
robot = "reachy"
# ==========================================

versions_list = ["bookstore", "small_warehouse", "small_house", "office", "hospital"]
# versions_list = ["small_warehouse_prediction"]

# versions_list = ["small_house"]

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
small_warehouse_prediction_positions = [
    [0.0, 8.0],
    [0.0, -8.0],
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
hospital_positions = [
    [0.0, 9.0],
    [9.9, -8.0],
    [-8.08, -4.91],
    [8.08, -19.0],
    [-9.0, -17.9],
    [-8.99, -26.98],
]

if version_choice == "bookstore":
    start_position = random.choice(bookstore_positions)
    bookstore_positions.remove(start_position)
    goal_position = random.choice(bookstore_positions)
elif version_choice == "small_warehouse":
    start_position = random.choice(small_warehouse_positions)
    small_warehouse_positions.remove(start_position)
    goal_position = random.choice(small_warehouse_positions)
elif version_choice == "small_warehouse_prediction":
    start_position = random.choice(small_warehouse_prediction_positions)
    small_warehouse_prediction_positions.remove(start_position)
    goal_position = random.choice(small_warehouse_prediction_positions)
elif version_choice == "small_house":
    start_position = random.choice(small_house_positions)
    small_house_positions.remove(start_position)
    goal_position = random.choice(small_house_positions)
elif version_choice == "office":
    start_position = random.choice(office_positions)
    office_positions.remove(start_position)
    goal_position = random.choice(office_positions)
elif version_choice == "hospital":
    start_position = random.choice(hospital_positions)
    hospital_positions.remove(start_position)
    goal_position = random.choice(hospital_positions)


class ROS2LaunchManager:
    def __init__(self, launch_file_name, max_test_time=10):

        rclpy.init()

        self.launch_file_name = launch_file_name
        self.max_test_time = max_test_time
        self.launch_service = LaunchService()
        self.shutdown_thread = None

        self.current_time = 0
        self.goal_reached = False

        self.social_nav_benchmark_dir = FindPackageShare(
            package="social_nav_benchmark"
        ).find("social_nav_benchmark")

        # node
        self.node = rclpy.create_node("test_launch_manager")

        self.goal_reached_sub = self.node.create_subscription(
            Bool, "/goal_reached", self.goal_reached_callback, 1
        )

        clock_qos_profile = QoSProfile(
            reliability=rclpy.qos.ReliabilityPolicy.BEST_EFFORT, depth=1
        )

        self.clock_sub = self.node.create_subscription(
            Clock, "/clock", self.clock_callback, clock_qos_profile
        )

    def goal_reached_callback(self, msg):
        if msg.data:
            self.goal_reached = True

    def clock_callback(self, msg):
        self.current_time = msg.clock.sec

    def setup_launch(self):
        # Create the launch description from the launch file
        launch_description = IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                self.social_nav_benchmark_dir + "/launch/" + self.launch_file_name
            ),
            launch_arguments={
                "version": str(version_choice),
                "x_pose": str(start_position[0]),
                "y_pose": str(start_position[1]),
                "x_goal": str(goal_position[0]),
                "y_goal": str(goal_position[1]),
                "use_rviz": str(rviz_gui),
                "use_gazebo_gui": str(gazebo_gui),
            }.items(),
        )
        # Include the launch description in the launch service
        self.launch_service.include_launch_description(launch_description)

    def timed_shutdown(self):
        while self.current_time < self.max_test_time and not self.goal_reached:
            rclpy.spin_once(self.node)
        self.launch_service.shutdown()
        self.node.get_logger().warning("Finishing test")
        rclpy.shutdown()
        sys.exit()

    def run(self):
        # Setup the launch
        self.setup_launch()

        # Start the timed shutdown in a separate thread
        self.shutdown_thread = threading.Thread(target=self.timed_shutdown)
        self.shutdown_thread.start()

        # Run the launch service (this must be in the main thread)
        self.launch_service.run()

        # Ensure the shutdown thread completes
        self.shutdown_thread.join()


if __name__ == "__main__":
    # Path to the launch file
    launch_file_name = "/navistar_nav_stack/navistar_nav_stack_test.launch.py"

    # Create an instance of the ROS2LaunchManager
    manager = ROS2LaunchManager(launch_file_name, max_test_time=600)

    # Run the launch file and manage the lifecycle
    manager.run()
