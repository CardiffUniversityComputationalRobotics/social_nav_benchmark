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
    mapping_config_file_param = DeclareLaunchArgument(
        "mapping_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/cadrl_nav_stack/esc_move_base_mapping.yaml",
        ],
        description="Configuration file for mapping.",
    )

    planning_config_file_param = DeclareLaunchArgument(
        "planning_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/cadrl_nav_stack/esc_move_base_planning.yaml",
        ],
        description="Configuration file for planning.",
    )

    cadrl_config_file_param = DeclareLaunchArgument(
        "cadrl_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/cadrl_nav_stack/cadrl_params.yaml",
        ],
        description="Configuration file for CADRL drive.",
    )

    grid_map_viz_config_file_param = DeclareLaunchArgument(
        "grid_map_viz_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/kino_smf_nav_stack/grid_map_kino_smf.yaml",
        ],
        description="Configuration file for control.",
    )
    # ! NODES

    mapping_node = TimerAction(
        period=10.0,
        actions=[
            Node(
                package="esc_move_base_mapping",
                executable="esc_move_base_mapper",
                name="esc_move_base_mapper",
                output="screen",
                parameters=[LaunchConfiguration("mapping_config_file")],
                on_exit=Shutdown(),
            )
        ],
    )

    grid_map_viz_node = Node(
        package="grid_map_visualization",
        executable="grid_map_visualization",
        name="grid_map_visualization",
        output="screen",
        parameters=[LaunchConfiguration("grid_map_viz_config_file")],
    )

    cadrl_drive_node = Node(
        package="cadrl_ros",
        executable="cadrl_node_3d",
        name="cadrl_node",
        output="screen",
        parameters=[LaunchConfiguration("cadrl_config_file")],
        on_exit=Shutdown(),
    )

    ped_to_ford_node = Node(
        package="cadrl_ros",
        executable="ped_to_ford",
        name="ped_to_ford",
        output="screen",
        on_exit=Shutdown(),
    )

    dwb_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            [
                social_nav_benchmark_dir,
                "/launch/dwb_nav_stack/dwb_nav_stack_drive.launch.py",
            ]
        ),
    )

    planning_node = Node(
        package="esc_move_base_planning",
        executable="esc_move_base_planner",
        name="esc_move_base_planner",
        output="screen",
        parameters=[LaunchConfiguration("planning_config_file")],
        on_exit=Shutdown(),
        emulate_tty=True,
    )

    # ! LAUNCH DESCRIPTION DECLARATION
    ld = LaunchDescription()

    # ! PARAMETERS
    ld.add_action(mapping_config_file_param)
    ld.add_action(planning_config_file_param)
    ld.add_action(grid_map_viz_config_file_param)
    ld.add_action(cadrl_config_file_param)

    # ! NODES
    ld.add_action(mapping_node)
    ld.add_action(grid_map_viz_node)
    ld.add_action(ped_to_ford_node)
    ld.add_action(cadrl_drive_node)

    # ld.add_action(dwb_launch)
    ld.add_action(planning_node)

    return ld
