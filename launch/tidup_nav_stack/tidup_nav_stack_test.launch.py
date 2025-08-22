from launch import LaunchDescription
from launch_ros.substitutions import FindPackageShare
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument
from launch_ros.actions import Node
from launch.substitutions import LaunchConfiguration
from launch.actions import TimerAction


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

    # ! NODES

    tidup_requester_node = Node(
        package="social_nav_benchmark",
        executable="tidup_nav_stack_requester",
        name="tidup_nav_stack_requester",
        output="screen",
        parameters=[
            {
                "x_goal": LaunchConfiguration("x_goal"),
                "y_goal": LaunchConfiguration("y_goal"),
            }
        ],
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
            "metrics_config_file": social_nav_benchmark_dir
            + "/config/tidup_nav_stack/tidup_metrics.yaml"
        }.items(),
    )

    tidup_nav_stack_drive_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            [
                social_nav_benchmark_dir,
                "/launch/tidup_nav_stack/",
                "tidup_nav_stack_drive.launch.py",
            ]
        )
    )

    tidup_nav_stack_drive_requester_launch_delayed = TimerAction(
        period=30.0, actions=[tidup_requester_node, tidup_nav_stack_drive_launch]
    )

    # ! LAUNCH DESCRIPTION DECLARATION
    ld = LaunchDescription()

    ld.add_action(x_goal_param)
    ld.add_action(y_goal_param)

    # ld.add_action(tidup_requester_node)

    # ! LAUNCH FILES
    ld.add_action(scenario_sim_launch)
    ld.add_action(metrics_recorder_launch)
    # ld.add_action(tidup_nav_stack_drive_launch)

    ld.add_action(tidup_nav_stack_drive_requester_launch_delayed)

    return ld
