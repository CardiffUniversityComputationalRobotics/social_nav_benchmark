# social_nav_benchmark

The purpose of this project is to benchmark several social robot navigation approaches automatically using the packages [social_nav_sims](https://github.com/CardiffUniversityComputationalRobotics/social_nav_sims) and [social_nav_metrics](https://github.com/CardiffUniversityComputationalRobotics/social_nav_metrics).

## Installation

Follow these steps to install:

```bash
cucr-get install ros-social_nav_benchmark
```

Install the necessary navigation framework, for example the navigation system from [https://github.com/CardiffUniversityComputationalRobotics/social-multi-fed-nav-stack](https://github.com/CardiffUniversityComputationalRobotics/social-multi-fed-nav-stack) can be installed as:

```bash
cucr-get install ros-smf_move_base_planning
```

## Prepare configuration files

To run automatic tests, there are different configurations that need to be defined. An example definition of these tests can be found in the `launch`, `social_nav_benchmark` and `config` folder. In each of the aforementioned folders, there is a directory with the name of the navigation system to test. The different configurations that can be defined are stated below:

### `config` folder

The config folder will contain all of the necessary parameters. In the case of the metrics, these are defined in a `yaml` file according to the documentation in the `social_nav_metrics` package.

Additionally, it also contains the configurations required for the parameters of the navigation framework.

### `launch` folder

The launch folder instead usually contains two specific launch files. One that is responsible to execute the navigation system and usually ends in `drive.launch.py`, this launch file contains all necessary nodes to be run such as mapping, planning and control.

The other file ends in `test.launch.py` which contains all the nodes required to run the automatic test. This launch file includes the `drive.launch.py` and also includes launch files from `social_nav_sims` and `social_nav_metrics` that are responsible to launch the simulation and metrics recording.

### `social_nav_benchmark` folder

Finally, in this folder, there will be three files, one to send the request of goal to the navigation system (`requester.py`), another responsible for running a complete test (`tests_launcher.py`) and a file that runs the complete test iteratively `test_maker.sh`.

The `requester.py` file send a request with the required type of message to the navigation system so that the robot starts moving.

The `test_launcher.py` file contains a specific configuration that is used to launch the `test.launch.py` file from the launch folder for a specific amount of time.

Finally, the `test_maker.sh` file has some shell commands that run the `tests_launcher.py` file continuously for a specific number of times.

To run the whole test and benchmark, you are supposed to run the `test_maker.sh` file from the terminal.
