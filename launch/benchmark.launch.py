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
    robot = LaunchConfiguration("robot")
    scenario = LaunchConfiguration("scenario")
    max_n_runs = LaunchConfiguration("max_n_runs")
    scenario_pose_file = LaunchConfiguration("scenario_pose_file")

    nav_stack_param = DeclareLaunchArgument(
        "nav_stack",
        default_value="kino_smf",
        description=(
            "Navigation stack name, for example kino_smf, smf, sfm or psmm."
        ),
    )

    robot_param = DeclareLaunchArgument(
        "robot",
        default_value="stretch",
        description="Robot name used both in simulation and benchmark resets.",
    )

    scenario_param = DeclareLaunchArgument(
        "scenario",
        default_value="small_house",
        description="Scenario name used for the simulator world and pose set.",
    )

    max_n_runs_param = DeclareLaunchArgument(
        "max_n_runs",
        default_value="150",
        description="Number of benchmark runs to execute.",
    )

    scenario_pose_file_param = DeclareLaunchArgument(
        "scenario_pose_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/scenarios_poses/scenario_",
            scenario,
            ".yaml",
        ],
        description="Scenario pose file consumed by the benchmark manager.",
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
        ),
        launch_arguments={
            "robot": robot,
            "version": scenario,
        }.items(),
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
            {
                "robot": robot,
                "max_n_runs": max_n_runs,
                "scenario_pose_file": scenario_pose_file,
            },
        ],
    )

    # ! LAUNCH DESCRIPTION DECLARATION
    ld = LaunchDescription()

    ld.add_action(nav_stack_param)
    ld.add_action(robot_param)
    ld.add_action(scenario_param)
    ld.add_action(max_n_runs_param)
    ld.add_action(scenario_pose_file_param)
    ld.add_action(benchmark_config_file_param)

    # ! LAUNCH FILES
    ld.add_action(scenario_sim_launch)
    ld.add_action(metrics_recorder_launch)
    ld.add_action(nav_stack_drive_launch)
    ld.add_action(benchmark_manager_node)

    return ld
