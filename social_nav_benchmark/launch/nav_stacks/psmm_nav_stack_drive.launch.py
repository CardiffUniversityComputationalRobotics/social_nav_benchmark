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
    sarl_utils_pkg = get_package_share_directory('sarl_utils')
    social_nav_metrics_pkg = get_package_share_directory('social_nav_metrics')

    benchmark_config_file = LaunchConfiguration("benchmark_config_file")
    metrics_config_file = LaunchConfiguration("metrics_config_file")
    nav_scenario = LaunchConfiguration("nav_scenario")

    ld = LaunchDescription()

    # ! PARAMETERS

    benchmark_config_file_param = DeclareLaunchArgument(
        "benchmark_config_file",
        default_value=[
            main_pkg,
            "/config/psmm_nav_stack/psmm_benchmark.yaml",
        ],
        
        description="Configuration file for benchmark.",
    )
    ld.add_action(benchmark_config_file_param)

    metrics_config_file_param = DeclareLaunchArgument(
        "metrics_config_file",
        default_value=[
            main_pkg,
            "/config/psmm_nav_stack/psmm_metrics.yaml",
        ],
        
        description="Configuration file for metrics.",
    )
    ld.add_action(metrics_config_file_param)

    declare_scenario_cmd = DeclareLaunchArgument(
        "nav_scenario",
        default_value="1",
        description="which scenario use",
    )
    ld.add_action(declare_scenario_cmd)

    psmm_config_file_param = DeclareLaunchArgument(
        "psmm_config_file",
        default_value=[
            main_pkg,
            "/config/psmm_nav_stack/psmm_params.yaml",
        ],
        description="Configuration file for psmm nav stack.",
    )
    ld.add_action(psmm_config_file_param)

    # ! NODES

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

    psmm_node = Node(
        package="psmm_drive",
        executable="psmm_drive_server",
        name="psmm_drive_node",
        output="screen",
        parameters=[LaunchConfiguration("psmm_config_file")],
        on_exit=Shutdown(),
    )
    ld.add_action(psmm_node)

    hrvo_node = Node(
        package="psmm_drive",
        executable="hrvo_compact",
        name="hrvo_node",
        output="screen",
        parameters=[LaunchConfiguration("psmm_config_file")],
        on_exit=Shutdown(),
    )
    ld.add_action(hrvo_node)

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
