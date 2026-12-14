from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import EnvironmentVariable, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():

    # ! PACKAGES DIR
    social_nav_sims_dir = FindPackageShare(package="social_nav_sims").find(
        "social_nav_sims"
    )
    social_nav_metrics_dir = FindPackageShare(package="social_nav_metrics").find(
        "social_nav_metrics"
    )
    social_nav_benchmark_dir = FindPackageShare(package="social_nav_benchmark").find(
        "social_nav_benchmark"
    )

    # ! PARAMETERS
    scenario = LaunchConfiguration("scenario")
    version = LaunchConfiguration("version")
    nav_stack = LaunchConfiguration("nav_stack")
    robot = LaunchConfiguration("robot")
    robot_entity_name = LaunchConfiguration("robot_entity_name")
    max_n_runs = LaunchConfiguration("max_n_runs")
    max_run_time = LaunchConfiguration("max_run_time")
    scenario_pose_file = LaunchConfiguration("scenario_pose_file")
    metrics_config_file = LaunchConfiguration("metrics_config_file")
    respawn_service_name = LaunchConfiguration("respawn_service_name")
    respawn_delay_after_goal = LaunchConfiguration("respawn_delay_after_goal")
    erase_map_delay_after_respawn = LaunchConfiguration("erase_map_delay_after_respawn")
    seed = LaunchConfiguration("seed")
    first_run = LaunchConfiguration("first_run")
    results_dir = LaunchConfiguration("results_dir")
    goal_tolerance = LaunchConfiguration("goal_tolerance")

    scenario_param = DeclareLaunchArgument(
        "scenario",
        default_value="small_house",
        description=(
            "Deprecated alias for version. It selects the simulator world "
            "and scenario pose set when version is not explicitly provided."
        ),
    )

    version_param = DeclareLaunchArgument(
        "version",
        default_value=scenario,
        description=(
            "Scenario version used by the simulator and to choose the "
            "scenario pose file."
        ),
    )

    nav_stack_param = DeclareLaunchArgument(
        "nav_stack",
        default_value="kino_smf",
        description=("Navigation stack name, for example kino_smf, smf, sfm or psmm."),
    )

    robot_param = DeclareLaunchArgument(
        "robot",
        default_value="stretch",
        description=(
            "Robot to simulate, selecting "
            "social_nav_sims/launch/robots/<robot>.launch.py."
        ),
    )

    robot_entity_name_param = DeclareLaunchArgument(
        "robot_entity_name",
        default_value=robot,
        description=(
            "Gazebo model name used in respawn requests. Defaults to robot, "
            "which is correct for stretch. The turtlebot3 simulation spawns "
            "its model as turtlebot3_waffle, so set it explicitly there."
        ),
    )

    max_n_runs_param = DeclareLaunchArgument(
        "max_n_runs",
        default_value="150",
        description="Number of benchmark runs to execute.",
    )

    max_run_time_param = DeclareLaunchArgument(
        "max_run_time",
        default_value="600.0",
        description="Maximum time in seconds allowed for each benchmark run.",
    )

    scenario_pose_file_param = DeclareLaunchArgument(
        "scenario_pose_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/scenarios_poses/scenario_",
            version,
            ".yaml",
        ],
        description="Scenario pose file consumed by the benchmark manager.",
    )

    metrics_config_file_param = DeclareLaunchArgument(
        "metrics_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/nav_stacks/",
            nav_stack,
            "_nav_stack/",
            nav_stack,
            "_metrics.yaml",
        ],
        description=("Metrics recorder parameter file selected from the nav stack."),
    )

    respawn_service_name_param = DeclareLaunchArgument(
        "respawn_service_name",
        default_value="/respawn_robot",
        description=("ROS service used by the benchmark manager to respawn the robot."),
    )

    respawn_delay_after_goal_param = DeclareLaunchArgument(
        "respawn_delay_after_goal",
        default_value="0.5",
        description=("Delay after the pre-respawn map erase before respawning."),
    )

    erase_map_delay_after_respawn_param = DeclareLaunchArgument(
        "erase_map_delay_after_respawn",
        default_value="0.5",
        description=("Delay after respawning before requesting the map to be erased."),
    )

    benchmark_config_file_param = DeclareLaunchArgument(
        "benchmark_config_file",
        default_value=[
            social_nav_benchmark_dir,
            "/config/benchmark_manager.yaml",
        ],
        description="Configuration file for the benchmark manager node.",
    )

    seed_param = DeclareLaunchArgument(
        "seed",
        default_value="0",
        description=(
            "Seed of the start/goal schedule (every ordered pair once per "
            "cycle) and of the crowd's random draws. Saved in the run log."
        ),
    )

    first_run_param = DeclareLaunchArgument(
        "first_run",
        default_value="1",
        description="Run to start from. With max_n_runs:=1 it replays one run's query.",
    )

    results_dir_param = DeclareLaunchArgument(
        "results_dir",
        default_value=[EnvironmentVariable("HOME"), "/social_nav_benchmark/results"],
        description="Folder of the run log and the metrics file (created if missing).",
    )

    goal_tolerance_param = DeclareLaunchArgument(
        "goal_tolerance",
        default_value="0.5",
        description=(
            "A reported success only counts if the ground-truth position of "
            "the robot is within this distance (m) of the goal."
        ),
    )

    # ! EXTERNAL LAUNCH FILES
    scenario_sim_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            [social_nav_sims_dir, "/launch/", "scenario_sim.launch.py"]
        ),
        launch_arguments={
            "robot": robot,
            "version": version,
            "seed": seed,  # reaches the crowd simulator (pedsim simulator_launch.py)
        }.items(),
    )

    metrics_recorder_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            [social_nav_metrics_dir, "/launch/", "metrics_recorder.launch.py"]
        ),
        launch_arguments={
            "metrics_config_file": metrics_config_file,
            "csv_dir": results_dir,
            "csv_name": [nav_stack, "_", version, "_seed", seed, "_metrics.csv"],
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

    benchmark_manager_node = TimerAction(
        period=20.0,
        actions=[
            Node(
                package="social_nav_benchmark",
                executable="benchmark_manager",
                name="benchmark_manager_node",
                output="screen",
                parameters=[
                    LaunchConfiguration("benchmark_config_file"),
                    {
                        "robot": robot_entity_name,
                        "max_n_runs": max_n_runs,
                        "max_run_time": max_run_time,
                        "scenario_pose_file": scenario_pose_file,
                        "respawn_service_name": respawn_service_name,
                        "respawn_delay_after_goal": respawn_delay_after_goal,
                        "erase_map_delay_after_respawn": erase_map_delay_after_respawn,
                        "seed": seed,
                        "first_run": first_run,
                        "approach": nav_stack,
                        "scenario": version,
                        "goal_tolerance": goal_tolerance,
                        "run_log_file": [
                            results_dir,
                            "/",
                            nav_stack,
                            "_",
                            version,
                            "_seed",
                            seed,
                            "_runs.csv",
                        ],
                    },
                ],
            )
        ],
    )

    # ! LAUNCH DESCRIPTION DECLARATION
    ld = LaunchDescription()

    ld.add_action(scenario_param)
    ld.add_action(version_param)
    ld.add_action(nav_stack_param)
    ld.add_action(robot_param)
    ld.add_action(robot_entity_name_param)
    ld.add_action(max_n_runs_param)
    ld.add_action(max_run_time_param)
    ld.add_action(scenario_pose_file_param)
    ld.add_action(metrics_config_file_param)
    ld.add_action(respawn_service_name_param)
    ld.add_action(respawn_delay_after_goal_param)
    ld.add_action(erase_map_delay_after_respawn_param)
    ld.add_action(benchmark_config_file_param)
    ld.add_action(seed_param)
    ld.add_action(first_run_param)
    ld.add_action(results_dir_param)
    ld.add_action(goal_tolerance_param)

    # ! LAUNCH FILES
    ld.add_action(scenario_sim_launch)
    ld.add_action(metrics_recorder_launch)
    ld.add_action(nav_stack_drive_launch)
    ld.add_action(benchmark_manager_node)

    return ld
