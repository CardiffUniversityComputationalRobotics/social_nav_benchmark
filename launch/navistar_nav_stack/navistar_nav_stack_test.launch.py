from launch import LaunchDescription
from launch_ros.substitutions import FindPackageShare
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument
from launch_ros.actions import Node
from launch.substitutions import LaunchConfiguration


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

    navistar_requester_node = Node(
        package="social_nav_benchmark",
        executable="navistar_nav_stack_requester",
        name="navistar_nav_stack_requester",
        output="screen",
        parameters=[
            social_nav_benchmark_dir
            + "/config/navistar_nav_stack/navistar_params.yaml",
            {
                "x_goal": LaunchConfiguration("x_goal"),
                "y_goal": LaunchConfiguration("y_goal"),
                # LaunchConfiguration("mapping_config_file")],
            },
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
            + "/config/navistar_nav_stack/navistar_metrics.yaml"
        }.items(),
    )

    navistar_nav_stack_drive_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            [
                social_nav_benchmark_dir,
                "/launch/navistar_nav_stack/",
                "navistar_nav_stack_drive.launch.py",
            ]
        )
    )

    # ! LAUNCH DESCRIPTION DECLARATION
    ld = LaunchDescription()

    ld.add_action(x_goal_param)
    ld.add_action(y_goal_param)

    ld.add_action(navistar_requester_node)

    # ! LAUNCH FILES
    ld.add_action(scenario_sim_launch)
    ld.add_action(metrics_recorder_launch)
    ld.add_action(navistar_nav_stack_drive_launch)

    return ld
