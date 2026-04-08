import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, TextSubstitution, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():

    # Setup project paths
    pkg_project = get_package_share_directory("social_nav_sims")
    pkg_stretch_gz_sim = get_package_share_directory('stretch_gz_sim')

    # Launch configuration variables specific to simulation
    world = LaunchConfiguration("world")
    scenario = LaunchConfiguration("scenario")
    use_gui = LaunchConfiguration("use_gui")
    x_pose = LaunchConfiguration("x_pose")
    y_pose = LaunchConfiguration("y_pose")
    ld = LaunchDescription()

    declare_use_gui_cmd = DeclareLaunchArgument(
        "use_gui",
        default_value= "true",
        description="use GUI of gz sim",
    )
    ld.add_action(declare_use_gui_cmd)

    declare_world_cmd = DeclareLaunchArgument(
        "world",
        default_value="museum",
        description="Version of the world to show.",
    )
    ld.add_action(declare_world_cmd)

    declare_scenario_cmd = DeclareLaunchArgument(
        "scenario",
        default_value="1",
        description="which scenario use",
    )
    ld.add_action(declare_scenario_cmd)

    declare_x_pose_cmd = DeclareLaunchArgument(
        name="x_pose",
        default_value="-4.0",
        description="X initial position for robot",
    )
    ld.add_action(declare_x_pose_cmd)

    declare_y_pose_cmd = DeclareLaunchArgument(
        name="y_pose",
        default_value="4.0",
        description="Y initial position for robot",
    )
    ld.add_action(declare_y_pose_cmd)

    # GZ Sim project paths
    pkg_world_name = [TextSubstitution(text='cucr_worlds_'), world]
    pkg_world = FindPackageShare(pkg_world_name)
    world_path = PathJoinSubstitution([pkg_world, 'worlds', 'pedsim.sdf'])

    stretch_gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_stretch_gz_sim, 'launch', 'stretch_gz_sim.launch.py')),
        launch_arguments={
            'world_path': world_path,
            'use_gui' : use_gui,
            'x_pose' : x_pose,
            'y_pose' : y_pose
        }.items(),
    )
    ld.add_action(stretch_gazebo)

    static_tf_publisher = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='static_tf_publisher',
        output='screen',
        arguments=[
            '0', '0', '0',
            '0', '0', '0', '1',
            'map',
            'odom'
        ]
    )
    ld.add_action(static_tf_publisher)

    # Start pedsim simulator
    pedsim_launch_cmd = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_project, "launch", "agent_sim.launch.py")
        ),
        launch_arguments={
            "world": world,
            "scenario" : scenario,
        }.items(),
    )
    ld.add_action(pedsim_launch_cmd)

    return ld


