from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, Shutdown
from launch.actions import TimerAction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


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
            "/config/nav_stacks/cadrl_nav_stack/esc_move_base_mapping.yaml",
        ],
        description="Configuration file for mapping.",
    )

    planning_config_file_param = DeclareLaunchArgument(
        "planning_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/nav_stacks/cadrl_nav_stack/esc_move_base_planning.yaml",
        ],
        description="Configuration file for planning.",
    )

    hateb_config_file_param = DeclareLaunchArgument(
        "hateb_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/nav_stacks/hateb_nav_stack/hateb_move_base_planning.yaml",
        ],
        description="Configuration file for HATEB drive.",
    )

    grid_map_viz_config_file_param = DeclareLaunchArgument(
        "grid_map_viz_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/nav_stacks/kino_smf_nav_stack/grid_map_kino_smf.yaml",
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

    hateb_planning_node = Node(
        package="hateb_local_planner",
        executable="hateb_local_planner_node",
        name="hateb_local_planner_node",
        output="screen",
        parameters=[LaunchConfiguration("hateb_config_file")],
        on_exit=Shutdown(),
    )

    global_planning_node = Node(
        package="esc_move_base_planning",
        executable="esc_move_base_planner",
        name="esc_move_base_planner",
        output="screen",
        parameters=[LaunchConfiguration("planning_config_file")],
        on_exit=Shutdown(),
        emulate_tty=True,
    )

    human_traj_predict_node = TimerAction(
            period=5.0,
            actions=[
                # Node(
                #     package="human_traj_predictor",
                #     executable="human_traj_predictor_node",
                #     name="human_traj_predictor_node",
                #     output="screen",
                # )
                Node(
                    package="people_prediction",
                    executable="constant_velocity_prediction",
                    name="constant_velocity_prediction",
                    output="screen",
                    on_exit=Shutdown(),
                )
            ],
        )

    # ! LAUNCH DESCRIPTION DECLARATION
    ld = LaunchDescription()

    # ! PARAMETERS
    ld.add_action(human_traj_predict_node)
    ld.add_action(mapping_config_file_param)
    ld.add_action(planning_config_file_param)
    ld.add_action(grid_map_viz_config_file_param)
    ld.add_action(hateb_config_file_param)

    # ! NODES
    ld.add_action(mapping_node)
    ld.add_action(grid_map_viz_node)
    ld.add_action(hateb_planning_node)

    ld.add_action(global_planning_node)

    return ld
