# social_nav_benchmark

`social_nav_benchmark` runs repeatable ROS 2 social navigation benchmarks using
[`social_nav_sims`](https://github.com/CardiffUniversityComputationalRobotics/social_nav_sims)
for simulation and
[`social_nav_metrics`](https://github.com/CardiffUniversityComputationalRobotics/social_nav_metrics)
for metric recording.

The ROS 2 version uses one parameterized benchmark launch file. You no longer
need a separate test launcher, requester, or shell loop for every navigation
stack. The benchmark manager publishes goals, resets the simulated robot, and
asks the metrics recorder to save results after each run.

## Installation

Build the package in a ROS 2 colcon workspace with the simulator, metrics, and
navigation stack packages you want to benchmark:

```bash
mkdir -p ~/ros/humble/social_nav_ws/src
cd ~/ros/humble/social_nav_ws/src

# Clone or otherwise install these packages and the nav stacks you need:
# - social_nav_benchmark
# - social_nav_sims
# - social_nav_metrics
# - your selected navigation stack packages

cd ~/ros/humble/social_nav_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
```

## Running A Benchmark

Run the top-level launch file and select the scenario and navigation stack with
launch arguments:

```bash
ros2 launch social_nav_benchmark benchmark.launch.py \
  nav_stack:=kino_smf \
  version:=small_house \
  robot:=stretch \
  max_n_runs:=150 \
  max_run_time:=600.0
```

The available `nav_stack` values are the names under
`launch/nav_stacks/*_nav_stack`, for example:

```text
cadrl, drlvo, dwb, esc, hateb, kino_smf, navistar, psmm, sfm, smf, tidup
```

The available `version` values are the scenario pose files under
`config/scenarios_poses`, for example:

```text
bookstore, hospital, office, small_house, small_warehouse,
small_warehouse_prediction
```

`scenario` is still accepted as a deprecated alias for `version`.

## Launch Arguments

`benchmark.launch.py` composes the simulator, metrics recorder, selected
navigation stack, and benchmark manager. The most useful arguments are:

| Argument | Default | Description |
| --- | --- | --- |
| `nav_stack` | `kino_smf` | Selects `launch/nav_stacks/<nav_stack>_nav_stack/<nav_stack>_nav_stack_drive.launch.py`. |
| `version` | value of `scenario` | Selects the simulator version and default scenario pose file. |
| `robot` | `stretch` | Robot model name used by simulation and respawn requests. |
| `max_n_runs` | `150` | Number of benchmark runs. |
| `max_run_time` | `600.0` | Maximum duration of each run in seconds. |
| `scenario_pose_file` | `config/scenarios_poses/scenario_<version>.yaml` | Start/goal pose list used by the benchmark manager. |
| `metrics_config_file` | `config/nav_stacks/<nav_stack>_nav_stack/<nav_stack>_metrics.yaml` | Metrics recorder parameter file. |
| `benchmark_config_file` | `config/benchmark_manager.yaml` | Benchmark manager defaults. |
| `respawn_service_name` | `/respawn_robot` | Service used to move the robot between runs. |
| `respawn_delay_after_goal` | `0.5` | Delay after the pre-respawn map erase before respawning. |
| `erase_map_delay_after_respawn` | `0.5` | Delay after respawning before erasing the map again. |

Example with custom files:

```bash
ros2 launch social_nav_benchmark benchmark.launch.py \
  nav_stack:=smf \
  version:=office \
  metrics_config_file:=/absolute/path/to/smf_metrics.yaml \
  benchmark_config_file:=/absolute/path/to/benchmark_manager.yaml
```

## Configuration Layout

The main benchmark configuration is in `config/benchmark_manager.yaml`. The
launch file overrides `robot`, `max_n_runs`, `max_run_time`,
`scenario_pose_file`, `respawn_service_name`, `respawn_delay_after_goal`, and
`erase_map_delay_after_respawn` from launch arguments, so the YAML can hold
sensible defaults while each run can still be changed from the command line.
The YAML also controls the delay between the second map erase and the next goal
with `goal_publish_delay`.

Scenario pose files live in `config/scenarios_poses` and use this format:

```yaml
version: small_house
positions:
  - [7.36, -2.11]
  - [-0.29, 2.71]
```

Each run randomly selects one start pose and a different goal pose from this
list.

Navigation-stack-specific files live under:

```text
config/nav_stacks/<nav_stack>_nav_stack/
launch/nav_stacks/<nav_stack>_nav_stack/
```

The metrics YAML controls output paths such as `csv_dir`, `approach_name`, and
`csv_name`. The drive launch file starts the nodes required by that navigation
stack and can declare its own arguments for mapping, planning, control, or
stack-specific parameter files.

## Benchmark Topic And Service Contract

The benchmark manager uses these interfaces:

| Interface | Direction | Purpose |
| --- | --- | --- |
| `/goal_pose` (`geometry_msgs/PoseStamped`) | published | Goal sent to the navigation stack. |
| `/goal_available` (`std_msgs/Bool`) | published | Indicates whether the current run has an active goal. |
| `/save_metrics` (`std_msgs/Bool`) | published | Requests metrics to be saved at the end of a run. |
| `/stop_motion` (`std_msgs/Bool`) | published | Holds navigation stopped during reset. |
| `/erase_map` (`std_msgs/Bool`) | published | Requests the mapper to clear its map before and after respawn. |
| `cmd_vel` (`geometry_msgs/Twist`) | published | Sends a zero velocity command during reset. |
| `/goal_reached` (`std_msgs/Bool`) | subscribed | Marks the current run as successful. |
| `/respawn_robot` (`ros_gz_interfaces/srv/SetEntityPose`) | client | Respawns the robot at the next start pose. |

If your stack uses different names, update its parameter files or remappings so
it connects to these benchmark interfaces.

## Adding A Navigation Stack

To add a stack named `my_stack`:

1. Add `launch/nav_stacks/my_stack_nav_stack/my_stack_nav_stack_drive.launch.py`.
2. Add `config/nav_stacks/my_stack_nav_stack/my_stack_metrics.yaml`.
3. Add any stack-specific parameter files in the same config directory.
4. Make sure the drive launch starts the required nodes and connects them to
   the benchmark topics above.
5. Run it with:

```bash
ros2 launch social_nav_benchmark benchmark.launch.py nav_stack:=my_stack
```
