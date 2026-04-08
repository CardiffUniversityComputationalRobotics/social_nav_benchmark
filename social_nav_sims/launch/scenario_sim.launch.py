import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.substitutions import LaunchConfiguration, TextSubstitution, PathJoinSubstitution
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.conditions import IfCondition
from launch_ros.actions import Node


def generate_launch_description():

    # Setup project paths
    pkg_project = get_package_share_directory("social_nav_sims")

    # Launch configuration variables
    robot = LaunchConfiguration("robot")
    scenario = LaunchConfiguration("scenario")
    world = LaunchConfiguration("world")
    use_gui = LaunchConfiguration("use_gui")
    use_rviz_sim = LaunchConfiguration("use_rviz_sim")
    rviz_file = LaunchConfiguration("rviz_file")
    x_pose = LaunchConfiguration("x_pose")
    y_pose = LaunchConfiguration("y_pose")
    ld = LaunchDescription()

    declare_robot_cmd = DeclareLaunchArgument(
        "robot",
        default_value="stretch",
        description="Robot to simulate",
    )
    ld.add_action(declare_robot_cmd)

    declare_world_cmd = DeclareLaunchArgument(
        "world",
        default_value="museum",
        description="world used in simulation",
    )
    ld.add_action(declare_world_cmd)

    declare_use_gui_cmd = DeclareLaunchArgument(
        "use_gui",
        default_value= "false",
        description="use GUI of gz-sim",
    )
    ld.add_action(declare_use_gui_cmd)

    declare_use_rviz_cmd = DeclareLaunchArgument(
        "use_rviz_sim",
        default_value= "false",
        description="use Rviz",
    )
    ld.add_action(declare_use_rviz_cmd)

    declare_rviz_file_cmd = DeclareLaunchArgument(
        "rviz_file",
        default_value= "stretch",
        description="Name of Rviz file",
    )
    ld.add_action(declare_rviz_file_cmd)

    declare_scenario_cmd = DeclareLaunchArgument(
        "scenario",
        default_value="1",
        description="which scenario use",
    )
    ld.add_action(declare_scenario_cmd)

    declare_x_pose_cmd = DeclareLaunchArgument(
        name="x_pose",
        default_value="0.0",
        description="X initial position for robot",
    )
    ld.add_action(declare_x_pose_cmd)

    declare_y_pose_cmd = DeclareLaunchArgument(
        name="y_pose",
        default_value="0.0",
        description="Y initial position for robot",
    )
    ld.add_action(declare_y_pose_cmd)
    
    # Start robot simulation with PedSim
    sim_start_file = [robot, TextSubstitution(text=".launch.py")]
    sim_start = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([pkg_project, "launch", sim_start_file])
        ),
        launch_arguments={
            'world': world,
            'use_gui' : use_gui, 
            'scenario' : scenario,
            'x_pose' : x_pose,
            'y_pose' : y_pose
        }.items(),
    )
    ld.add_action(sim_start)

    rviz_file_ = [robot, TextSubstitution(text=".rviz")]
    rviz_file_path = PathJoinSubstitution([pkg_project, 'rviz', rviz_file_])
    rviz_node_cmd = Node(
        package="rviz2",
        executable="rviz2",
        name="rviz2",
        output="screen",
        arguments=["-d", rviz_file_path],
        condition=IfCondition(use_rviz_sim),
    )
    ld.add_action(rviz_node_cmd)

    return ld
