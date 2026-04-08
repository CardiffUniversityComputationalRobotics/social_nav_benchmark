import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, Shutdown
from launch_ros.actions import Node
from launch.substitutions import LaunchConfiguration
from launch.actions import TimerAction
from launch import LaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.actions import IncludeLaunchDescription


def generate_launch_description():

    # ! PACKAGES DIR
    main_pkg = get_package_share_directory('social_nav_benchmark')
    sas_mapper_pkg = get_package_share_directory('sas_mapper')
    social_nav_metrics_pkg = get_package_share_directory('social_nav_metrics')

    control_config_file = LaunchConfiguration("control_config_file")
    benchmark_config_file = LaunchConfiguration("benchmark_config_file")
    metrics_config_file = LaunchConfiguration("metrics_config_file")
    nav_scenario = LaunchConfiguration("nav_scenario")

    ld = LaunchDescription()

    # ! PARAMETERS

    control_config_file_param = DeclareLaunchArgument(
        "control_config_file",
        default_value=[
            main_pkg,
            "/config/sas_nav_stack/sas_control.yaml",
        ],
        
        description="Configuration file for control.",
    )
    ld.add_action(control_config_file_param)

    benchmark_config_file_param = DeclareLaunchArgument(
        "benchmark_config_file",
        default_value=[
            main_pkg,
            "/config/sas_nav_stack/sas_benchmark.yaml",
        ],
        
        description="Configuration file for benchmark.",
    )
    ld.add_action(benchmark_config_file_param)

    metrics_config_file_param = DeclareLaunchArgument(
        "metrics_config_file",
        default_value=[
            main_pkg,
            "/config/sas_nav_stack/sas_metrics.yaml",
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

    # ! NODES
    sas_mapper = TimerAction(
        period=0.0,
        actions=[  
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(
                    os.path.join(sas_mapper_pkg, 'launch', 'sas_mapper.launch.py')
                ),
                launch_arguments={
                    "_scenario_": nav_scenario
                }.items(),
            )
        ]
    )
    ld.add_action(sas_mapper)

    sas_planner = TimerAction(
        period=2.0,
        actions=[ 
            Node(
                package="sas_planner",
                executable="sas_planner",
                name="sas_planner",
                output="both",
                on_exit=Shutdown(),
            )
        ]
    )
    ld.add_action(sas_planner)

    control_node = TimerAction(
        period=4.0,
        actions=[
            Node(
                package="sas_control",
                executable="base_controller",
                name="sas_controller",
                output="both",
                parameters=[control_config_file],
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
                executable="occlusion_tester",
                name="occlusion_tester",
                output="screen",
                on_exit=Shutdown(),
            )
        ]
    )
    ld.add_action(occlusion_tester_node)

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
