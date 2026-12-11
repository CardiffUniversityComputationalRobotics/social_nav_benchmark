from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, Shutdown, TimerAction
from launch_ros.actions import Node
from launch.substitutions import LaunchConfiguration
from launch_ros.substitutions import FindPackageShare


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
            "/config/nav_stacks/cadrl_nav_stack/esc_move_base_mapping.yaml",
        ],
        description="Configuration file for mapping.",
    )

    prediction_config_file_param = DeclareLaunchArgument(
        "prediction_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/nav_stacks/tdp_nav_stack/tdp_prediction.yaml",
        ],
        description="Configuration file for prediction.",
    )

    planning_config_file_param = DeclareLaunchArgument(
        "planning_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/nav_stacks/tdp_nav_stack/tdp_planner.yaml",
        ],
        description="Configuration file for planning.",
    )

    control_config_file_param = DeclareLaunchArgument(
        "control_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/nav_stacks/tdp_nav_stack/tdp_controller.yaml",
        ],
        description="Configuration file for control.",
    )

    map_topic_param = DeclareLaunchArgument(
        "map_topic",
        default_value="/full",
        description="Map topic used by the planner.",
    )

    grid_map_viz_config_file_param = DeclareLaunchArgument(
        "grid_map_viz_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/nav_stacks/tidup_nav_stack/grid_map_tidup.yaml",
        ],
        description="Configuration file for control.",
    )

    prediction_delay_time = 8.0
    nav_stack_delay_time = 10.0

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

    prediction_node = TimerAction(
        period=prediction_delay_time,
        actions=[
            Node(
                package="people_prediction",
                executable="constant_velocity_prediction",
                name="constant_velocity_prediction",
                output="screen",
                parameters=[LaunchConfiguration("prediction_config_file")],
                on_exit=Shutdown(),
            )
        ],
    )

    planner_node = TimerAction(
        period=nav_stack_delay_time,
        actions=[
            Node(
                package="tdp_nav",
                executable="tdp_planner",
                name="tdp_planner",
                output="screen",
                parameters=[
                    LaunchConfiguration("planning_config_file"),
                    {"map_topic": LaunchConfiguration("map_topic")},
                ],
                on_exit=Shutdown(),
                emulate_tty=True,
            )
        ],
    )

    controller_node = TimerAction(
        period=nav_stack_delay_time,
        actions=[
            Node(
                package="tdp_nav",
                executable="tdp_controller",
                name="tdp_controller",
                output="screen",
                parameters=[LaunchConfiguration("control_config_file")],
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

    # ! LAUNCH DESCRIPTION DECLARATION
    ld = LaunchDescription()

    # ! PARAMETERS
    ld.add_action(mapping_config_file_param)
    ld.add_action(prediction_config_file_param)
    ld.add_action(planning_config_file_param)
    ld.add_action(control_config_file_param)
    ld.add_action(map_topic_param)
    ld.add_action(grid_map_viz_config_file_param)

    # ! NODES
    ld.add_action(prediction_node)
    ld.add_action(mapping_node)
    ld.add_action(planner_node)
    ld.add_action(controller_node)
    ld.add_action(grid_map_viz_node)

    return ld
