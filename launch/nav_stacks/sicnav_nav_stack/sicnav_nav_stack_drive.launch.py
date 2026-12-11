from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, Shutdown
from launch.actions import TimerAction
from launch.substitutions import EnvironmentVariable, LaunchConfiguration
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

    sicnav_config_file_param = DeclareLaunchArgument(
        "sicnav_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/nav_stacks/sicnav_nav_stack/sicnav_params.yaml",
        ],
        description="Configuration file for SICNav drive.",
    )

    grid_map_viz_config_file_param = DeclareLaunchArgument(
        "grid_map_viz_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/nav_stacks/kino_smf_nav_stack/grid_map_kino_smf.yaml",
        ],
        description="Configuration file for control.",
    )

    acados_dir_param = DeclareLaunchArgument(
        "acados_dir",
        default_value=[EnvironmentVariable("HOME"), "/acados"],
        description="Acados v0.2.6 checkout, built and installed in place.",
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

    # started first: the solver is generated and compiled on the first launch
    # of each solver shape (cached after), which needs the head start before
    # the first goal is published
    sicnav_node = Node(
        package="sicnav_ros",
        executable="sicnav_node",
        name="sicnav_node",
        output="screen",
        parameters=[LaunchConfiguration("sicnav_config_file")],
        additional_env={
            "ACADOS_SOURCE_DIR": LaunchConfiguration("acados_dir"),
            "LD_LIBRARY_PATH": [
                LaunchConfiguration("acados_dir"),
                "/lib:",
                EnvironmentVariable("LD_LIBRARY_PATH", default_value=""),
            ],
        },
        on_exit=Shutdown(),
        emulate_tty=True,
    )

    planning_node = TimerAction(
        period=15.0,
        actions=[
            Node(
                package="esc_move_base_planning",
                executable="esc_move_base_planner",
                name="esc_move_base_planner",
                output="screen",
                parameters=[LaunchConfiguration("planning_config_file")],
                on_exit=Shutdown(),
                emulate_tty=True,
            )
        ],
    )

    # ! LAUNCH DESCRIPTION DECLARATION
    ld = LaunchDescription()

    # ! PARAMETERS
    ld.add_action(mapping_config_file_param)
    ld.add_action(planning_config_file_param)
    ld.add_action(grid_map_viz_config_file_param)
    ld.add_action(sicnav_config_file_param)
    ld.add_action(acados_dir_param)

    # ! NODES
    ld.add_action(sicnav_node)
    ld.add_action(mapping_node)
    ld.add_action(grid_map_viz_node)

    ld.add_action(planning_node)

    return ld
