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

    crowdsurfer_config_file_param = DeclareLaunchArgument(
        "crowdsurfer_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/nav_stacks/crowdsurfer_nav_stack/crowdsurfer_params.yaml",
        ],
        description="Configuration file for CrowdSurfer drive.",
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

    # started first: loading the VQ-VAE, PixelCNN and jax takes long enough
    # that it needs the head start before the first goal is published
    crowdsurfer_node = Node(
        package="crowdsurfer_ros",
        executable="crowdsurfer_node",
        name="crowdsurfer_node",
        output="screen",
        parameters=[LaunchConfiguration("crowdsurfer_config_file")],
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
    ld.add_action(crowdsurfer_config_file_param)

    # ! NODES
    ld.add_action(crowdsurfer_node)
    ld.add_action(mapping_node)
    ld.add_action(grid_map_viz_node)

    ld.add_action(planning_node)

    return ld
