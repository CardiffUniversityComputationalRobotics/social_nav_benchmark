import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, Shutdown
from launch_ros.actions import Node
from launch.substitutions import LaunchConfiguration
from launch.actions import TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.actions import IncludeLaunchDescription

def generate_launch_description():

    # ! PACKAGES DIR
    main_pkg = get_package_share_directory('social_nav_benchmark')
    social_nav_metrics_pkg = get_package_share_directory('social_nav_metrics')
    sarl_utils_pkg = get_package_share_directory('sarl_utils')
    benchmark_config_file = LaunchConfiguration("benchmark_config_file")
    metrics_config_file = LaunchConfiguration("metrics_config_file")
    nav_scenario = LaunchConfiguration("nav_scenario")

    ld = LaunchDescription()

    # ! PARAMETERS

    benchmark_config_file_param = DeclareLaunchArgument(
        "benchmark_config_file",
        default_value=[
            main_pkg,
            "/config/smf_nav_stack/smf_benchmark.yaml",
        ],
        
        description="Configuration file for benchmark.",
    )
    ld.add_action(benchmark_config_file_param)

    metrics_config_file_param = DeclareLaunchArgument(
        "metrics_config_file",
        default_value=[
            main_pkg,
            "/config/smf_nav_stack/smf_metrics.yaml",
        ],
        
        description="Configuration file for metrics.",
    )
    ld.add_action(metrics_config_file_param)

    declare_scenario_cmd = DeclareLaunchArgument(
        "nav_scenario",
        default_value="0",
        description="which scenario use",
    )
    ld.add_action(declare_scenario_cmd)
    
    mapping_config_file_param = DeclareLaunchArgument(
        "mapping_config_file",
        default_value=[
            main_pkg,
            "/config/smf_nav_stack/smf_move_base_mapping.yaml",
        ],
        description="Configuration file for mapping.",
    )
    ld.add_action(mapping_config_file_param)

    planning_config_file_param = DeclareLaunchArgument(
        "planning_config_file",
        default_value=[
            main_pkg,
            "/config/smf_nav_stack/smf_move_base_planning.yaml",
        ],
        description="Configuration file for planning.",
    )
    ld.add_action(planning_config_file_param)

    control_config_file_param = DeclareLaunchArgument(
        "control_config_file",
        default_value=[
            main_pkg,
            "/config/smf_nav_stack/smf_move_base_control.yaml",
        ],
        description="Configuration file for control.",
    )
    ld.add_action(control_config_file_param)

    grid_map_viz_config_file_param = DeclareLaunchArgument(
        "grid_map_viz_config_file",
        default_value=[
            main_pkg,
            "/config/smf_nav_stack/grid_map_smf.yaml",
        ],
        description="Configuration file for control.",
    )
    ld.add_action(grid_map_viz_config_file_param)

    # ! NODES
    mapping_node = TimerAction(
        period=0.0,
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
    ld.add_action(mapping_node)

    grid_map_viz_node = TimerAction(
        period=1.0,
        actions=[
            Node(
                package="grid_map_visualization",
                executable="grid_map_visualization",
                name="grid_map_visualization",
                output="log",
                parameters=[LaunchConfiguration("grid_map_viz_config_file")],
                on_exit=Shutdown(),
            )
        ],
    )
    ld.add_action(grid_map_viz_node)

    planning_node = mapping_node = TimerAction(
        period=4.0,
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
    ld.add_action(planning_node)

    control_node = TimerAction(
        period=8.0,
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
    ld.add_action(control_node)

    benchmark_manager_node = TimerAction(
        period=10.0,
        actions=[  
            Node(
                package="social_nav_benchmark",
                executable="benchmark_manager",
                name="benchmark_manager_node",
                output="screen",
                parameters=[benchmark_config_file],
                on_exit=Shutdown(),
            )
        ]
    )
    ld.add_action(benchmark_manager_node)

    metrics_manager_node = TimerAction(
        period=10.0,
        actions=[  
            Node(
                package="social_nav_benchmark",
                executable="metrics_manager.py",
                name="metrics_manager_node",
                output="screen",
                parameters=[metrics_config_file],
                on_exit=Shutdown(),
            )
        ]
    )
    ld.add_action(metrics_manager_node)

    occlusion_tester_node = TimerAction(
        period=10.0,
        actions=[  
            Node(
                package="sas_perception",
                executable="smf_occlusion_tester",
                name="smf_occlusion_tester",
                output="screen",
                on_exit=Shutdown(),
            )
        ]
    )
    ld.add_action(occlusion_tester_node)

    sarl_utils = TimerAction(
        period=0.0,
        actions=[  
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(
                    os.path.join(sarl_utils_pkg, 'launch', 'sarl_utils.launch.py')),
            )
        ]
    )
    ld.add_action(sarl_utils)

    collision_counter_node = TimerAction(
        period=10.0,
        actions=[  
            Node(
                package="social_nav_metrics",
                executable="collision_counter",
                name="collision_counter_node",
                output="screen",
                parameters=[metrics_config_file],
                on_exit=Shutdown(),
            )
        ]
    )
    ld.add_action(collision_counter_node)

    full_group_data_ = TimerAction(
        period=1.0,
        actions=[  
            Node(
                package="sas_perception",
                executable="full_group_publisher",
                name="full_group_publisher",
                output="screen",
                parameters=[
                    {
                        "nav_scenario": nav_scenario
                    }
                ],
                on_exit=Shutdown(),
            )
        ]
    )
    ld.add_action(full_group_data_)

    return ld