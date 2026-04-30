from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.substitutions import FindPackageShare
from launch.actions import DeclareLaunchArgument, Shutdown
from launch_ros.actions import Node
from launch.substitutions import LaunchConfiguration
from launch.actions import TimerAction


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
            "/config/nav_stacks/smf_nav_stack/smf_move_base_mapping.yaml",
        ],
        description="Configuration file for mapping.",
    )

    planning_config_file_param = DeclareLaunchArgument(
        "planning_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/nav_stacks/smf_nav_stack/smf_move_base_planning.yaml",
        ],
        description="Configuration file for planning.",
    )

    control_config_file_param = DeclareLaunchArgument(
        "control_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/nav_stacks/smf_nav_stack/smf_move_base_control.yaml",
        ],
        description="Configuration file for control.",
    )

    grid_map_viz_config_file_param = DeclareLaunchArgument(
        "grid_map_viz_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/nav_stacks/smf_nav_stack/grid_map_smf.yaml",
        ],
        description="Configuration file for control.",
    )

    nav_stack_delay_time = 20.0

    # ! NODES
    mapping_node = TimerAction(
        period=nav_stack_delay_time,
        actions=[
            Node(
                package="smf_move_base_mapping",
                executable="smf_move_base_mapper",
                name="smf_move_base_mapper",
                output="screen",
                parameters=[LaunchConfiguration("mapping_config_file")],
                on_exit=Shutdown(),
            )
        ],
    )

    planning_node = TimerAction(
        period=nav_stack_delay_time,
        actions=[
            Node(
                package="smf_move_base_planning",
                executable="smf_move_base_planner",
                name="smf_move_base_planner",
                output="screen",
                parameters=[LaunchConfiguration("planning_config_file")],
                on_exit=Shutdown(),
                emulate_tty=True,
            )
        ],
    )

    control_node = TimerAction(
        period=nav_stack_delay_time,
        actions=[
            Node(
                package="smf_move_base_control",
                executable="base_controller",
                name="smf_move_base_controller",
                output="screen",
                parameters=[LaunchConfiguration("control_config_file")],
                on_exit=Shutdown(),
            )
        ],
    )

    grid_map_viz_node = TimerAction(
        period=nav_stack_delay_time,
        actions=[
            Node(
                package="grid_map_visualization",
                executable="grid_map_visualization",
                name="grid_map_visualization",
                output="screen",
                parameters=[LaunchConfiguration("grid_map_viz_config_file")],
            )
        ],
    )

    # ! LAUNCH DESCRIPTION DECLARATION
    ld = LaunchDescription()

    # ! PARAMETERS
    ld.add_action(mapping_config_file_param)
    ld.add_action(planning_config_file_param)
    ld.add_action(control_config_file_param)
    ld.add_action(grid_map_viz_config_file_param)

    # ! NODES
    ld.add_action(mapping_node)
    ld.add_action(planning_node)
    ld.add_action(control_node)
    ld.add_action(grid_map_viz_node)

    return ld
