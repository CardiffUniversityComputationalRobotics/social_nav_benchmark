from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():

    # ! PACKAGES DIR
    social_nav_sims_dir = FindPackageShare(package="social_nav_sims").find(
        "social_nav_sims"
    )
    social_nav_metrics_dir = FindPackageShare(
        package="social_nav_metrics"
    ).find("social_nav_metrics")
    social_nav_benchmark_dir = FindPackageShare(
        package="social_nav_benchmark"
    ).find("social_nav_benchmark")

    # ! PARAMETERS
    nav_stack = LaunchConfiguration("nav_stack")

    x_goal_param = DeclareLaunchArgument(
        "x_goal",
        default_value="0.0",
        description="X goal to request.",
    )

    y_goal_param = DeclareLaunchArgument(
        "y_goal",
        default_value="0.0",
        description="Y goal to request.",
    )

    nav_stack_param = DeclareLaunchArgument(
        "nav_stack",
        default_value="kino_smf",
        description=(
            "Navigation stack name, for example kino_smf, smf, sfm or psmm."
        ),
    )

    benchmark_config_file_param = DeclareLaunchArgument(
        "benchmark_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/benchmark_manager.yaml",
        ],
        description="Configuration file for the benchmark manager node.",
    )

    # ! EXTERNAL LAUNCH FILES
    scenario_sim_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            [social_nav_sims_dir, "/launch/", "scenario_sim.launch.py"]
        )
    )

    metrics_recorder_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            [social_nav_metrics_dir, "/launch/", "metrics_recorder.launch.py"]
        ),
        launch_arguments={
            "metrics_config_file": [
                social_nav_benchmark_dir,
                "/config/nav_stacks/",
                nav_stack,
                "_nav_stack/",
                nav_stack,
                "_metrics.yaml",
            ]
        }.items(),
    )

    nav_stack_drive_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            [
                social_nav_benchmark_dir,
                "/launch/nav_stacks/",
                nav_stack,
                "_nav_stack/",
                nav_stack,
                "_nav_stack_drive.launch.py",
            ]
        )
    )

    benchmark_manager_node = Node(
        package="social_nav_benchmark",
        executable="benchmark_manager",
        name="benchmark_manager_node",
        output="screen",
        parameters=[
            LaunchConfiguration("benchmark_config_file"),
            {"nav_stack": nav_stack},
        ],
    )

    # ! LAUNCH DESCRIPTION DECLARATION
    ld = LaunchDescription()

    ld.add_action(x_goal_param)
    ld.add_action(y_goal_param)
    ld.add_action(nav_stack_param)
    ld.add_action(benchmark_config_file_param)

    # ! LAUNCH FILES
    ld.add_action(scenario_sim_launch)
    ld.add_action(metrics_recorder_launch)
    ld.add_action(nav_stack_drive_launch)
    ld.add_action(benchmark_manager_node)

    return ld
