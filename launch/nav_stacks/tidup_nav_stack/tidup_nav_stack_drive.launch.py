from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, Shutdown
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
            "/config/nav_stacks/tidup_nav_stack/tidup_move_base_mapping.yaml",
        ],
        description="Configuration file for mapping.",
    )

    planning_config_file_param = DeclareLaunchArgument(
        "planning_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/nav_stacks/tidup_nav_stack/tidup_move_base_planning.yaml",
        ],
        description="Configuration file for planning.",
    )

    control_config_file_param = DeclareLaunchArgument(
        "control_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/nav_stacks/tidup_nav_stack/tidup_move_base_control.yaml",
        ],
        description="Configuration file for control.",
    )

    grid_map_viz_config_file_param = DeclareLaunchArgument(
        "grid_map_viz_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/nav_stacks/tidup_nav_stack/grid_map_tidup.yaml",
        ],
        description="Configuration file for control.",
    )

    # ! NODES
    mapping_node = Node(
        package="tidup_move_base_mapping",
        executable="tidup_move_base_mapper",
        name="tidup_move_base_mapper",
        output="screen",
        parameters=[LaunchConfiguration("mapping_config_file")],
        on_exit=Shutdown(),
    )

    human_traj_predict_node = Node(
        package="human_traj_predictor",
        executable="human_traj_predictor_node",
        name="human_traj_predictor_node",
        output="screen",
    )

    # planning_node = Node(
    #     package="tidup_move_base_planning",
    #     executable="tidup_move_base_planner",
    #     name="tidup_move_base_planner",
    #     output="screen",
    #     parameters=[LaunchConfiguration("planning_config_file")],
    #     on_exit=Shutdown(),
    #     emulate_tty=True,
    #     # prefix=["valgrind --tool=callgrind --dump-instr=yes -v --instr-atstart=no"],
    # )

    global_planner_node = Node(
        package="tidup_move_base_planning",
        executable="global_planner",
        name="global_planner",
        output="screen",
        parameters=[LaunchConfiguration("planning_config_file")],
        emulate_tty=True,
        on_exit=Shutdown(),
    )

    local_planner_node = Node(
        package="tidup_move_base_planning",
        executable="local_planner",
        name="local_planner",
        output="screen",
        parameters=[LaunchConfiguration("planning_config_file")],
        emulate_tty=True,
        on_exit=Shutdown(),
    )

    control_node = Node(
        package="tidup_move_base_control",
        executable="timed_base_controller",
        name="tidup_move_base_controller",
        output="screen",
        parameters=[LaunchConfiguration("control_config_file")],
        on_exit=Shutdown(),
        emulate_tty=True,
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
    ld.add_action(planning_config_file_param)
    ld.add_action(control_config_file_param)
    ld.add_action(grid_map_viz_config_file_param)

    # ! NODES
    ld.add_action(human_traj_predict_node)
    ld.add_action(mapping_node)
    ld.add_action(global_planner_node)
    ld.add_action(local_planner_node)
    ld.add_action(control_node)
    ld.add_action(grid_map_viz_node)

    return ld
