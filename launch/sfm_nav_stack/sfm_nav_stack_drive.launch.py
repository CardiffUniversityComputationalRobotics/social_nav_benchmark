from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.substitutions import FindPackageShare
from launch.actions import DeclareLaunchArgument, Shutdown
from launch_ros.actions import Node
from launch.substitutions import LaunchConfiguration
from launch.actions import TimerAction
from launch import LaunchDescription
from launch_ros.substitutions import FindPackageShare
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.actions import IncludeLaunchDescription


def generate_launch_description():

    # ! PACKAGES DIR

    social_nav_benchmark_dir = FindPackageShare("social_nav_benchmark").find(
        "social_nav_benchmark"
    )

    # ! PARAMETERS

    # ! NODES

    dwb_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            [
                social_nav_benchmark_dir,
                "/launch/dwb_nav_stack/dwb_nav_stack_drive.launch.py",
            ]
        ),
    )

    # ! LAUNCH DESCRIPTION DECLARATION
    ld = LaunchDescription()

    # ! PARAMETERS

    # ! NODES
    ld.add_action(dwb_launch)

    return ld
