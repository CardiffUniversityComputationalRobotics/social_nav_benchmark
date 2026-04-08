# social_nav_sims

This package contains all the software to run demos of social robot navigation simulation, including robots, and dynamic and static social agents.

## Installation

To install the package, run the following commands in the terminal:

```bash
cucr-get update
cucr-get install ros-social_nav_sims
cucr-make
```

To use a specific robot, install the demos with the package of the robot available in the CUCR tool.

## Usage

First make sure you have one the robot packages installed for example by running:

```bash
cucr-get install ros-test_reachy_simulation_bringup
```

To test and use the social_nav_sims package, use the following launch run:

```bash
ros2 launch social_nav_sims scenario_sim.launch.py robot:=reachy version:=small_house use_rviz:=true run_pedsim_tf2:=false
```

If you want to check the whole arguments that can be configured, run:

```bash
ros2 launch social_nav_sims scenario_sim.launch.py --show-arguments
```
