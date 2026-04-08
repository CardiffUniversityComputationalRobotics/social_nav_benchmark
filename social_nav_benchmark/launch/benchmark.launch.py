from launch import LaunchDescription
from launch_ros.substitutions import FindPackageShare
from ament_index_python.packages import get_package_share_directory

from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument
from launch_ros.actions import Node
from launch.actions import TimerAction
from launch.substitutions import LaunchConfiguration, PythonExpression, PathJoinSubstitution

def generate_launch_description():

    # ! PACKAGES DIR
    main_pkg = FindPackageShare(package="social_nav_benchmark")
    main_pkg = get_package_share_directory('social_nav_benchmark')
    social_nav_sims_pkg = get_package_share_directory('social_nav_sims')

    # parameter configurations
    use_gui = LaunchConfiguration("use_gui")
    use_rviz = LaunchConfiguration("use_rviz")
    nav_stack = LaunchConfiguration("nav_stack")
    robot = LaunchConfiguration("robot")
    scenario = LaunchConfiguration("scenario")
    world = LaunchConfiguration("world")

    ld = LaunchDescription()

    # ! PARAMETERS

    declare_world_cmd = DeclareLaunchArgument(
        "world",
        default_value="museum",
        description="world used in simulation",
    )
    ld.add_action(declare_world_cmd)

    declare_scenario_cmd = DeclareLaunchArgument(
        "scenario",
        default_value="1",
        description="which scenario use",
    )
    ld.add_action(declare_scenario_cmd)

    declare_nav_stack_cmd = DeclareLaunchArgument(
        "nav_stack",
        default_value="sas",
        description="Navigation Stack to be tested",
    )
    ld.add_action(declare_nav_stack_cmd)

    declare_robot_cmd = DeclareLaunchArgument(
        "robot",
        default_value="stretch",
        description="Robot to simulate",
    )
    ld.add_action(declare_robot_cmd)

    declare_use_gui_cmd = DeclareLaunchArgument(
        "use_gui",
        default_value= "true",
        description="use GUI of gz-sim",
    )
    ld.add_action(declare_use_gui_cmd)

    declare_use_rviz_cmd = DeclareLaunchArgument(
        "use_rviz",
        default_value= "true",
        description="use Rviz",
    )
    ld.add_action(declare_use_rviz_cmd)

    # ! Start Simulation
    scenario_sim_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            [social_nav_sims_pkg, "/launch/", "scenario_sim.launch.py"]
        ),
        launch_arguments={
            "use_gui" : use_gui,
            'x_pose' : '4.0',
            'y_pose' : '7.0',
            'world': world,
            'scenario_' : scenario,
        }.items(),
    )
    ld.add_action(scenario_sim_launch)

    # ! Start Nav Benchmark
    launch_file = PythonExpression(["'", nav_stack, "' + '_nav_stack_see.launch.py'"])
    nav_system = TimerAction(
        period=10.0,
        actions=[  
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(
                    [main_pkg, "/launch/", "nav_stacks/" ,launch_file]
                ),
                launch_arguments={
                    'nav_scenario' : scenario,
                }.items(),
            )
        ]
    )
    ld.add_action(nav_system)

    # ! Start RVIZ
    rviz_file = PythonExpression(["'", nav_stack, "' + '_nav_stack.rviz'"])
    rviz_file_path = PathJoinSubstitution([main_pkg, 'rviz', rviz_file])
    rviz_node_cmd = Node(
        package="rviz2",
        executable="rviz2",
        name="rviz2",
        output="screen",
        arguments=["-d", rviz_file_path],
        condition=IfCondition(use_rviz),
    )
    ld.add_action(rviz_node_cmd)

    return ld