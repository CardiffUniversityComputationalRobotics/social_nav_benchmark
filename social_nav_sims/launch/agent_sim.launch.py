import os
from ament_index_python.packages import get_package_share_directory

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, TimerAction, IncludeLaunchDescription
from launch.substitutions import LaunchConfiguration, TextSubstitution, PathJoinSubstitution
from launch_ros.actions import Node
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    # Get the launch directory
    pkg_project = get_package_share_directory("social_nav_sims")
    pedsim_simulator_pkg = get_package_share_directory("pedsim_simulator")
    pedsim_visualizer_pkg = get_package_share_directory("pedsim_visualizer")

    # Launch configuration variables specific to simulation
    world = LaunchConfiguration("world")
    scenario = LaunchConfiguration("scenario")
    ld = LaunchDescription()
    
    # Declare pedsim scenario file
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

    #! LAUNCHES
    # Start pedsim simulator

    pedsim_config_file = os.path.join(pkg_project, 'config', 'agents_params.yaml')

    pkg_world_name = [TextSubstitution(text='cucr_worlds_'), world]
    pkg_world = FindPackageShare(pkg_world_name)
    scene_file_name = [TextSubstitution(text='scenario_'), scenario, TextSubstitution(text='.xml')]
    pedsim_scene_file = PathJoinSubstitution([pkg_world, 'pedsim', scene_file_name])

    pedsim_launch = TimerAction(
        period=1.0,
        actions=[
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(os.path.join(
                pedsim_simulator_pkg, 'launch', 'simulator_launch.py')),
                launch_arguments={
                'scene_file': pedsim_scene_file,
                'config_file': pedsim_config_file,
                'use_rviz': 'True',
                'run_pedsim_tf2': 'False'}.items()
            )
        ]
    )
    ld.add_action(pedsim_launch)

    # Spawn Agents from PedSim in Gazebo Sim 
    spawn_gz_pedsim = TimerAction(
        period=2.0,
        actions=[ 
            Node(
                package="pedsim_gz_plugin",
                executable="pedsim_world_generator",
                name="pedsim_world_generator",
                output="both",
            )
        ]
    )
    ld.add_action(spawn_gz_pedsim)

    # PedSim visualizer launch 
    # pedsim_viz_launch_cmd = IncludeLaunchDescription(
    #     PythonLaunchDescriptionSource(
    #         os.path.join(pedsim_visualizer_pkg, "launch", "visualizer_launch.py")
    #     )
    # )
    # ld.add_action(pedsim_viz_launch_cmd)

    return ld
