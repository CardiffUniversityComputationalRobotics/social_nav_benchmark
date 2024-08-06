from launch import LaunchDescription
from launch_ros.substitutions import FindPackageShare
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.actions import IncludeLaunchDescription


def generate_launch_description():

    # ! PACKAGES DIR
    nav2_bringup_dir = FindPackageShare("nav2_bringup").find("nav2_bringup")

    social_nav_benchmark_dir = FindPackageShare(package="social_nav_benchmark").find(
        "social_nav_benchmark"
    )

    # ! PARAMETERS

    # ! NODES

    # ! EXTERNAL LAUNCH FILES

    navigation_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            [nav2_bringup_dir, "/launch/navigation_launch.py"]
        ),
        launch_arguments={
            # "namespace": namespace,
            "use_sim_time": "true",
            # "autostart": autostart,
            "params_file": social_nav_benchmark_dir + "/config/dwb_nav_params.yaml",
            # "use_composition": use_composition,
            # "use_respawn": use_respawn,
            "container_name": "nav2_container",
        }.items(),
    )

    # ! LAUNCH DESCRIPTION DECLARATION
    ld = LaunchDescription()

    # ld.add_action(x_goal_param)
    # ld.add_action(y_goal_param)

    ld.add_action(navigation_launch)

    # ! LAUNCH FILES
    # ld.add_action(scenario_sim_launch)
    # ld.add_action(metrics_recorder_launch)
    # ld.add_action(sfm_nav_stack_drive_launch)

    return ld
