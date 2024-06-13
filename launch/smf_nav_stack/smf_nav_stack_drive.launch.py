import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.substitutions import FindPackageShare
from launch.actions import DeclareLaunchArgument
from launch_ros.actions import Node
from launch.substitutions import LaunchConfiguration


def generate_launch_description():

    # ! PACKAGES DIR
    social_nav_benchmark_dir = FindPackageShare(package="social_nav_benchmark").find(
        "social_nav_benchmark"
    )

    # ! PARAMETERS
    mapping_config_file_param = DeclareLaunchArgument(
        "mapping_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/smf_nav_stack/smf_nav_stack_mapping.yaml",
        ],
        description="Configuration file for mapping.",
    )

    # ! NODES
    mapping_node = Node(
        package="smf_move_base_mapping",
        executable="smf_move_base_mapper",
        name="smf_move_base_mapper",
        output="screen",
        parameters=[LaunchConfiguration("mapping_config_file")],
    )

    # ! LAUNCH DESCRIPTION DECLARATION
    ld = LaunchDescription()

    # ! PARAMETERS
    ld.add_action(mapping_config_file_param)

    # ! NODES
    ld.add_action(mapping_node)

    return ld
