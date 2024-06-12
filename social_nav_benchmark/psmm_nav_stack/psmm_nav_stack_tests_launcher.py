# precomputing of version and start goal

import random
import rospkg

rospack = rospkg.RosPack()

# ! configurations of robot and visualization
# ==========================================
gazebo_gui = False
rviz_gui = True
robot = "stretch"
# ==========================================


# versions_list = ["bookstore", "small_warehouse", "small_house", "office", "museum"]

versions_list = ["museum"]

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

museum_positions = [
    [1.88, 0.66],
    [0.1, -12.2],
    [-10.8, -13.0],
    [-25.2, -14.3],
    [-34.4, -4.2],
    [-34.4, 24.5],
    [-25.4, 34.5],
    [-11.6, 33.8],
    [-0.4, 33.8],
    [9.6, 36.0],
    [3.4, 22.3],
    [-10.4, 18.7],
    [-10.8, 2.9],
    [-17.9, 8.9],
    [9.5, -15.3],
    [-5.7, -4.0],
    [-12.0, -2.2],
    [-12.2, -10.0],
    [-18.7, -2.3],
    [-23.7, 2.2],
    [-23.7, 17.1],
    [-17.7, 23.8],
    [-11.6, 23.8],
    [-6.5, 23.8],
    [-0.4, 23.8],
    [1.0, 14.4],
    [1.0, 8.9],
    [-10.8, 8.9],
    [-5.7, 8.9],
    [8.0, 8.9],
    [8.0, -6.8],
    [5.0, -11.5],
    [12.3, -11.5],
    [8.0, 27.0],
    [5.0, 30.5],
    [12.6, 30.5],
]


if version_choice == "bookstore":
    import scenario_modifier_bookstore

    start_position = random.choice(bookstore_positions)
    bookstore_positions.remove(start_position)
    goal_position = random.choice(bookstore_positions)

elif version_choice == "small_warehouse":
    import scenario_modifier_small_warehouse

    start_position = random.choice(small_warehouse_positions)
    small_warehouse_positions.remove(start_position)
    goal_position = random.choice(small_warehouse_positions)

elif version_choice == "small_house":
    import scenario_modifier_small_house

    start_position = random.choice(small_house_positions)
    small_house_positions.remove(start_position)
    goal_position = random.choice(small_house_positions)

elif version_choice == "office":
    import scenario_modifier_office

    start_position = random.choice(office_positions)
    office_positions.remove(start_position)
    goal_position = random.choice(office_positions)

elif version_choice == "museum":

    start_position = random.choice(museum_positions)
    museum_positions.remove(start_position)
    goal_position = random.choice(museum_positions)


# =================

import time
import roslaunch
import rospy
from psmm_drive.msg import PSMMDriveActionResult
from rosgraph_msgs.msg import Clock
from std_msgs.msg import Bool

PROCESS_GENERATE_RUNNING = True


class ProcessListener(roslaunch.pmon.ProcessListener):
    """keeps track of the process from launch file"""

    global PROCESS_GENERATE_RUNNING

    def process_died(self, name, exit_code):
        global PROCESS_GENERATE_RUNNING
        PROCESS_GENERATE_RUNNING = False
        rospy.logwarn("%s died with code %s", name, exit_code)


def init_launch(
    launchfile,
    process_listener,
    version,
    start_position,
    goal_position,
    robot,
    rviz_gui,
    gazebo_gui,
):
    """initiates launch file runs it"""
    uuid = roslaunch.rlutil.get_or_generate_uuid(None, False)
    roslaunch.configure_logging(uuid)

    launch = roslaunch.parent.ROSLaunchParent(
        uuid,
        [
            (
                launchfile,
                [
                    "version:=" + version,
                    "x_pos:=" + str(start_position[0]),
                    "y_pos:=" + str(start_position[1]),
                    "x_goal:=" + str(goal_position[0]),
                    "y_goal:=" + str(goal_position[1]),
                    "robot:=" + robot,
                    "rviz_gui:=" + str(rviz_gui),
                    "gazebo_gui:=" + str(gazebo_gui),
                ],
            )
        ],
        process_listeners=[process_listener],
    )
    return launch


rospy.init_node("psmm_nav_stack_tests_launcher")

LAUNCH_FILE = (
    rospack.get_path("social_nav_benchmark")
    + "/launch/psmm_nav_stack/psmm_nav_stack_test.launch"
)

launch = init_launch(
    LAUNCH_FILE,
    ProcessListener(),
    version_choice,
    start_position,
    goal_position,
    robot,
    rviz_gui,
    gazebo_gui,
)
launch.start()

goal_reached = False


def goal_reached_callback(msg):
    global goal_reached
    if msg.result.result == "waypoint reached":
        goal_reached = True


rospy.Subscriber(
    "/psmm_drive_node/result",
    PSMMDriveActionResult,
    goal_reached_callback,
    queue_size=1,
)

current_time = 0

time.sleep(2)

max_test_time = rospy.get_param("/metrics_recorder/max_test_time", 400)

while (current_time < max_test_time) and (not goal_reached):
    rospy.sleep(1)
    current_time_msg = rospy.wait_for_message("clock", Clock)
    current_time = current_time_msg.clock.secs

launch.shutdown()
