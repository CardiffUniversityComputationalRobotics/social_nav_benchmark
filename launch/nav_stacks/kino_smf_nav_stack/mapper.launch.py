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
            "/config/nav_stacks/kino_smf_nav_stack/kino_smf_move_base_mapping.yaml",
        ],
        description="Configuration file for mapping.",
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
    mapping_node = Node(
        package="kino_smf_move_base_mapping",
        executable="kino_smf_move_base_mapper",
        name="kino_smf_move_base_mapper",
        output="screen",
        parameters=[LaunchConfiguration("mapping_config_file")],
        on_exit=Shutdown(),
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
    ld.add_action(grid_map_viz_config_file_param)

    # ! NODES
    ld.add_action(mapping_node)
    ld.add_action(grid_map_viz_node)

    return ld
