# Social Navigation Benchmark

ROS 2 package that runs repeatable social navigation benchmarks. One parameterized launch file composes four things — the simulation, the metrics recorder, the navigation stack under test, and a benchmark manager that drives the runs — and writes one CSV row per run.

Developed and tested on **ROS 2 Jazzy** with **Gazebo Harmonic (gz-sim 8)**.

| Piece | Package | Role |
| --- | --- | --- |
| Simulation | [`social_nav_sims`](https://github.com/CardiffUniversityComputationalRobotics/social_nav_sims) | Gazebo world, robot, PedSim pedestrians, OctoMap, respawn service. |
| Metrics | [`social_nav_metrics`](https://github.com/CardiffUniversityComputationalRobotics/social_nav_metrics) | Records social navigation metrics and appends a CSV row per run. |
| Pedestrians | [`pedsim_ros`](https://github.com/CardiffUniversityComputationalRobotics/pedsim_ros) | Social force crowd simulator, spawned as Gazebo actors. |
| Worlds | [`cucr_worlds`](https://github.com/CardiffUniversityComputationalRobotics/cucr_worlds) | Gazebo worlds, models and maps the simulations are built on. |
| Navigation | [`social-multi-fed-nav-stack`](https://github.com/CardiffUniversityComputationalRobotics/social-multi-fed-nav-stack) and others | The stack being benchmarked. |
| Orchestration | this package | Publishes goals, resets the robot between runs, triggers metric saves. |

Each of those packages documents its own requirements, installation and usage. This README covers installing them together and running a benchmark end to end.

## Contents

- [How a benchmark run works](#how-a-benchmark-run-works)
- [Requirements](#requirements)
- [Installation](#installation)
- [Quick test: two runs](#quick-test-two-runs)
- [Navigation stacks](#navigation-stacks)
- [Scenarios](#scenarios)
- [Results](#results)
- [Batch runs and timing](#batch-runs-and-timing)
- [Configuration](docs/configuration.md) — every launch argument and benchmark manager parameter
- [Adding a navigation stack](docs/adding-a-nav-stack.md) — the topic and service contract, and the files to add
- [Troubleshooting](docs/troubleshooting.md)

## How a benchmark run works

`benchmark.launch.py` starts the simulation, the metrics recorder and the chosen navigation stack, then starts `benchmark_manager`. The manager loops `max_n_runs` times over this cycle:

1. Respawn the robot at the start pose of the next start/goal pair, facing −x (yaw π), through `/respawn_robot`.
2. Publish a zero `cmd_vel` and request the mapper to erase its map.
3. Wait `goal_publish_delay`, then publish `/goal_pose` and `/goal_available: true`.
4. End the run when the stack publishes `/goal_reached: true`, or when `max_run_time` elapses. A reported success only counts if the ground-truth position of the robot (`/odom_groundtruth`) is within `goal_tolerance` of the goal, otherwise the run is a `false_report`. A run without a report is a `timeout`.
5. Publish `/goal_available: false`, `/stop_motion: true` and `/save_metrics: true`, so the recorder appends the row.
6. Erase the map again and go back to step 1 with the next start/goal pair.

The map erase and stop messages are optional: a stack that keeps no map can ignore them. The manager warns once if nothing subscribes to the map erase topic, and the run log records the number of subscribers.

The start/goal pairs come from a schedule that contains every ordered pair of different poses of the pose list once per cycle (20 pairs for 5 poses), shuffled with `seed`. Every approach run with the same seed therefore gets the same queries in the same order. Set `max_n_runs` to a multiple of the number of pairs so that every pair is run equally often. To repeat the query of run k on its own, for example with the GUI, add `first_run:=k max_n_runs:=1` with the same seed.

The social agents are not reset between runs. They keep walking, so that they stay blended in the scenario instead of starting every run from their spawn positions. `seed` also fixes the random draws of the crowd, so a benchmark always starts from the same crowd, but the crowd then reacts to the robot and differs between approaches. Compare approaches over many runs, not run by run.

The nodes come up on staggered timers so that the simulation is ready before the navigation stack attaches to it, so expect a startup delay before anything moves. The manager then waits for `/respawn_robot` to appear, retrying every `reset_retry_period`, and publishes the first goal `goal_publish_delay` after the first successful respawn. Both are counted in simulation time.

## Requirements

- ROS 2 Jazzy on Ubuntu 24.04, and Gazebo Harmonic through `ros_gz`.
- The source packages listed under [Installation](#installation). Everything else, `grid_map_visualization` included, is resolved by `rosdep`.

Only the `dwb` stack needs one more apt package, which `package.xml` does not declare because no other stack uses it:

```bash
sudo apt install ros-jazzy-nav2-bringup
```

## Installation

All packages go into one colcon workspace:

```bash
source /opt/ros/jazzy/setup.bash
mkdir -p ~/ros2_ws/src && cd ~/ros2_ws/src

git clone https://github.com/CardiffUniversityComputationalRobotics/social_nav_benchmark.git
git clone https://github.com/CardiffUniversityComputationalRobotics/social_nav_sims.git
git clone https://github.com/CardiffUniversityComputationalRobotics/social_nav_metrics.git
git clone https://github.com/CardiffUniversityComputationalRobotics/pedsim_ros.git
git clone https://github.com/CardiffUniversityComputationalRobotics/cucr_worlds.git
```

| Repository | Packages it provides |
| --- | --- |
| [`social_nav_benchmark`](https://github.com/CardiffUniversityComputationalRobotics/social_nav_benchmark) | this package |
| [`social_nav_sims`](https://github.com/CardiffUniversityComputationalRobotics/social_nav_sims) | `social_nav_sims` |
| [`social_nav_metrics`](https://github.com/CardiffUniversityComputationalRobotics/social_nav_metrics) | `social_nav_metrics` |
| [`pedsim_ros`](https://github.com/CardiffUniversityComputationalRobotics/pedsim_ros) | `pedsim`, `pedsim_msgs`, `pedsim_srvs`, `pedsim_utils`, `pedsim_simulator`, `pedsim_visualizer`, `pedsim_tf2`, `pedsim_gz_plugin`, `pedsim_rviz_plugin` |
| [`cucr_worlds`](https://github.com/CardiffUniversityComputationalRobotics/cucr_worlds) | `cucr_worlds_bookstore`, `cucr_worlds_hospital`, `cucr_worlds_house_museum`, `cucr_worlds_museum`, `cucr_worlds_office`, `cucr_worlds_small_house`, `cucr_worlds_small_warehouse` |

`cucr_worlds` ships only worlds, models, meshes and maps, which are distro independent.

### Navigation stack: `smf_move_base`

The stack benchmarked by `nav_stack:=smf` is [`social-multi-fed-nav-stack`](https://github.com/CardiffUniversityComputationalRobotics/social-multi-fed-nav-stack):

```bash
cd ~/ros2_ws/src
git clone https://github.com/CardiffUniversityComputationalRobotics/social-multi-fed-nav-stack.git
```

It provides `smf_move_base_msgs`, `smf_move_base_mapping`, `smf_move_base_planning` and `smf_move_base_control`. Its dependencies — OMPL, `grid_map`, OctoMap, `pcl_ros`, `laser_geometry` — are all apt packages that `rosdep` resolves, plus `pedsim_msgs`, which is already in the workspace. See that repository's README for its parameters and node interfaces.

The other stacks are covered under [Navigation stacks](#navigation-stacks).

### Robot: TurtleBot3 or Stretch RE1

The simulation is robot agnostic and the robot model lives in its own packages.

**TurtleBot3 Waffle** needs no extra cloning — `ros-jazzy-nav2-minimal-tb3-sim` and `ros-jazzy-turtlebot3-description` come from rosdep. This is the quickest way to get a benchmark running.

**Stretch RE1** needs two more repositories. `stretch_ros2` also holds packages the simulation does not use, some with heavy dependencies (PyTorch, RTAB-Map, OctoMap), so clone it outside the workspace and symlink only the four packages that are needed:

```bash
mkdir -p ~/ros2_repos && cd ~/ros2_repos
git clone https://github.com/CardiffUniversityComputationalRobotics/stretch_ros2.git
git clone https://github.com/CardiffUniversityComputationalRobotics/link_velocity_plugin.git

cd ~/ros2_ws/src
ln -s ~/ros2_repos/stretch_ros2/stretch_gz_sim .
ln -s ~/ros2_repos/stretch_ros2/stretch_description .
ln -s ~/ros2_repos/stretch_ros2/stretch_core .
ln -s ~/ros2_repos/stretch_ros2/hello_helpers .
ln -s ~/ros2_repos/link_velocity_plugin .
```

[`stretch_ros2`](https://github.com/CardiffUniversityComputationalRobotics/stretch_ros2) provides the Gazebo model of the robot and the URDF it builds on, and [`link_velocity_plugin`](https://github.com/CardiffUniversityComputationalRobotics/link_velocity_plugin) provides the default drive system. Details are in [`social_nav_sims/docs/stretch.md`](https://github.com/CardiffUniversityComputationalRobotics/social_nav_sims/blob/HEAD/docs/stretch.md).

### Build

```bash
cd ~/ros2_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
```

With `--symlink-install`, edits to `config/*.yaml` and `launch/*.launch.py` take effect without rebuilding. Editing `social_nav_benchmark/benchmark_manager.py` still needs `colcon build --packages-select social_nav_benchmark`.

To rebuild only this package:

```bash
colcon build --symlink-install --packages-select social_nav_benchmark
```

## Quick test: two runs

This runs the `smf` stack in the small house for two runs of two minutes each, which is enough to confirm the whole chain works and produces a CSV with two rows.

The results go to `~/social_nav_benchmark/results`, which is created if missing.

With the TurtleBot3:

```bash
ros2 launch social_nav_benchmark benchmark.launch.py \
  nav_stack:=smf \
  version:=small_house \
  robot:=turtlebot3 \
  robot_entity_name:=turtlebot3_waffle \
  mapping_config_file:=$(ros2 pkg prefix --share social_nav_benchmark)/config/nav_stacks/smf_nav_stack/smf_move_base_mapping_turtlebot3.yaml \
  max_n_runs:=2 \
  max_run_time:=120.0 \
  use_rviz:=true
```

Two arguments are specific to the TurtleBot3 and both are needed. `robot:=turtlebot3` selects the simulation, but the model Gazebo spawns is called `turtlebot3_waffle`, and that is the name respawn requests must use — hence `robot_entity_name`. The shipped mapping configs use the Stretch sensor frames, so the TurtleBot3 needs the `_turtlebot3` variant, which differs only in `laser_scan_frame` and `point_cloud_frame`.

With the Stretch RE1, both defaults are already correct:

```bash
ros2 launch social_nav_benchmark benchmark.launch.py \
  nav_stack:=smf \
  version:=small_house \
  robot:=stretch \
  max_n_runs:=2 \
  max_run_time:=120.0 \
  use_rviz:=true
```

Add `use_gazebo_gui:=False` to run headless, which is how longer benchmarks are normally run.

Watch for these lines in the console, in this order:

```text
[benchmark_manager_node] Loaded 5 poses from .../scenario_small_house.yaml
[benchmark_manager_node] Requested respawn for ... through /respawn_robot.
[benchmark_manager_node] Erase-map request sent after respawning robot at ...
[benchmark_manager_node] Run 1: published goal 3 (x, y) from start 1 (seed 0)
[benchmark_manager_node] Run 1: success, robot 0.15 m from the goal
[metrics_recorder_node]  Metrics for test saved.
[metrics_recorder_node]  Metrics saved after /save_metrics request. Waiting for a new goal.
```

`Waiting for respawn service /respawn_robot before relocating ...` before the respawn line is normal, as the manager retries until the simulation is up.

After the second run the manager prints a summary of the outcomes:

```text
Benchmark finished after 2 runs. Successes: 2, false reports (goal reported but robot more than 0.5 m away): 0, timeouts: 0. Run log: ~/social_nav_benchmark/results/smf_small_house_seed0_runs.csv
```

The manager then exits, but the simulation, the nav stack and the recorder keep running — press `Ctrl+C` to bring the launch down. Check the result:

```bash
cat ~/social_nav_benchmark/results/smf_small_house_seed0_runs.csv
cat ~/social_nav_benchmark/results/smf_planner/smf_small_house_seed0_metrics.csv
```

Each file should have a header row and two data rows. `social_nav_metrics` documents what every metrics column means.

Rows are appended, so a session with the same stack, scenario and seed adds to the same two files. Use a different `results_dir` to keep experiments apart.

## Navigation stacks

`nav_stack:=<name>` selects `launch/nav_stacks/<name>_nav_stack/<name>_nav_stack_drive.launch.py` and, by default, the matching metrics config `config/nav_stacks/<name>_nav_stack/<name>_metrics.yaml`.

Each stack needs the packages listed in [Installation](#installation) plus the repositories below, cloned into the same workspace. All of them are in the [CardiffUniversityComputationalRobotics](https://github.com/CardiffUniversityComputationalRobotics) GitHub organisation:

| `nav_stack` | Also needs | Repositories |
| --- | --- | --- |
| `smf` | `smf_move_base_mapping`, `smf_move_base_planning`, `smf_move_base_control` | [social-multi-fed-nav-stack](https://github.com/CardiffUniversityComputationalRobotics/social-multi-fed-nav-stack) |
| `kino_smf` | `kino_smf_move_base_mapping`, `kino_smf_move_base_planning`, `kino_smf_move_base_control` | [kino-smf-nav-stack](https://github.com/CardiffUniversityComputationalRobotics/kino-smf-nav-stack) |
| `esc` | `esc_move_base_mapping`, `esc_move_base_planning`, `esc_move_base_control` | [esc-nav-stack](https://github.com/CardiffUniversityComputationalRobotics/esc-nav-stack) |
| `psmm` | `psmm_drive`, plus `esc_move_base_mapping` and `esc_move_base_planning` | [psmm_drive](https://github.com/CardiffUniversityComputationalRobotics/psmm_drive), [esc-nav-stack](https://github.com/CardiffUniversityComputationalRobotics/esc-nav-stack) |
| `sfm` | `sfm_diff_drive`, plus `esc_move_base_mapping` and `esc_move_base_planning` | [sfm_diff_drive](https://github.com/CardiffUniversityComputationalRobotics/sfm_diff_drive), [esc-nav-stack](https://github.com/CardiffUniversityComputationalRobotics/esc-nav-stack) |
| `cadrl` | `cadrl_ros`, plus `esc_move_base_mapping` and `esc_move_base_planning` | [cadrl_ros](https://github.com/CardiffUniversityComputationalRobotics/cadrl_ros), [esc-nav-stack](https://github.com/CardiffUniversityComputationalRobotics/esc-nav-stack) |
| `drlvo` | `drl_vo`, plus `esc_move_base_mapping` and `esc_move_base_planning` | [drl_vo_nav](https://github.com/CardiffUniversityComputationalRobotics/drl_vo_nav), [esc-nav-stack](https://github.com/CardiffUniversityComputationalRobotics/esc-nav-stack) |
| `navistar` | `san_navistar_ros2`, plus `esc_move_base_mapping` and `esc_move_base_planning` | [san_navistar_ros2](https://github.com/CardiffUniversityComputationalRobotics/san_navistar_ros2), [esc-nav-stack](https://github.com/CardiffUniversityComputationalRobotics/esc-nav-stack) |
| `crowdsurfer` | `crowdsurfer_ros`, plus `esc_move_base_mapping` and `esc_move_base_planning` | [crowdsurfer_ros](https://github.com/CardiffUniversityComputationalRobotics/crowdsurfer_ros), [esc-nav-stack](https://github.com/CardiffUniversityComputationalRobotics/esc-nav-stack) |
| `dr_mpc` | `dr_mpc_ros`, plus `esc_move_base_mapping` and `esc_move_base_planning` | [dr_mpc_ros](https://github.com/CardiffUniversityComputationalRobotics/dr_mpc_ros), [esc-nav-stack](https://github.com/CardiffUniversityComputationalRobotics/esc-nav-stack) |
| `sicnav` | `sicnav_ros`, plus `esc_move_base_mapping` and `esc_move_base_planning` | [sicnav_ros](https://github.com/CardiffUniversityComputationalRobotics/sicnav_ros), [esc-nav-stack](https://github.com/CardiffUniversityComputationalRobotics/esc-nav-stack) |
| `hateb` | `hateb_local_planner`, `human_traj_predictor`, `people_prediction`, plus `esc_move_base_mapping` and `esc_move_base_planning` | [cohan_planner_multi](https://github.com/CardiffUniversityComputationalRobotics/cohan_planner_multi), [human_traj_predictor](https://github.com/CardiffUniversityComputationalRobotics/human_traj_predictor), `people_prediction` (private), [esc-nav-stack](https://github.com/CardiffUniversityComputationalRobotics/esc-nav-stack) |
| `tdp` | `tdp_nav`, `people_prediction`, plus `esc_move_base_mapping` | `tdp_nav` (private), `people_prediction` (private), [esc-nav-stack](https://github.com/CardiffUniversityComputationalRobotics/esc-nav-stack) |
| `tidup` | `tidup_move_base_mapping`, `tidup_move_base_planning`, `tidup_move_base_control`, `human_traj_predictor`, `people_prediction` | `tidup_move_base` (private), [human_traj_predictor](https://github.com/CardiffUniversityComputationalRobotics/human_traj_predictor), `people_prediction` (private) |
| `dwb` | Nav2, from apt (see [Requirements](#requirements)) | none |

Three of these repositories, `tidup_move_base`, `tdp_nav` and `people_prediction`, are private for now, so `tidup`, `tdp` and `hateb` cannot be run from a fresh install. They will be released later. Some of them, such as `tidup_move_base`, are part of research papers, which is why they are not public yet.

`crowdsurfer`, `dr_mpc` and `sicnav` also import their upstream code from a checkout named in their params file (`crowdsurfer_path`, `dr_mpc_path`, `sicnav_path`), and `sicnav` needs acados v0.2.6, passed as the `acados_dir` launch argument (default `$HOME/acados`). Those params, like the model paths in the `tidup` and `kino_smf` planning configs, ship as `/path/to/...` placeholders, so set them before a run.

`kino_smf` is the default value of the `nav_stack` argument, so pass `nav_stack:=` to run any other stack.

`dwb` brings up Nav2 instead and needs no extra repository, but `config/nav_stacks/dwb_nav_stack/dwb_nav_params.yaml` is written for Humble-era Nav2: the planner plugin is named `nav2_navfn_planner/NavfnPlanner`, which Jazzy rejects in favour of `nav2_navfn_planner::NavfnPlanner`, and the file has no sections for the `route_server` and `docking_server` lifecycle nodes that Jazzy's `navigation_launch.py` also brings up. It needs porting before it will run.

An invalid `nav_stack` value fails deep inside launch with a file-not-found on the drive launch file, because the path is built by string substitution with no existence check.

## Scenarios

`version:=<name>` selects the Gazebo world, the OctoMap, the PedSim scene and the start/goal pose list at once. These seven are complete:

```text
bookstore, hallway, hospital, office, small_house,
small_warehouse, small_warehouse_prediction
```

`social_nav_sims` also ships `museum`, `bookstore_no_agents` and `empty_default` worlds, but this package has no matching pose file for them, so they need a `scenario_pose_file` of your own.

Pose files live in `config/scenarios_poses/` and are plain lists of `[x, y]` positions:

```yaml
version: small_house
positions:
  - [7.36, -2.11]
  - [-0.29, 2.71]
  - [-7.82, 0.0]
```

Each run picks one position as the start and a different one as the goal, so a file needs at least two. Goals are published with identity orientation in the `map` frame.

`scenario` is accepted as a deprecated alias for `version`.

## Results

Each session writes two files under `results_dir` (default `~/social_nav_benchmark/results`, created if missing). The metrics, one row per run, go to `<results_dir>/<approach_name>/<nav_stack>_<version>_seed<seed>_metrics.csv`, where `approach_name` comes from the stack's metrics config (`config/nav_stacks/<nav_stack>_nav_stack/<nav_stack>_metrics.yaml`, for example `smf_planner`). The run log is described below. Rows are appended, so repeating a session with the same stack, scenario and seed adds to the same files and the run counter continues.

The columns and their units are documented in `social_nav_metrics`. `results/cadrl_planner/result_example.csv` in this repository is an example of the metrics file.

The benchmark manager also appends the conditions of each run to the run log `<results_dir>/<nav_stack>_<version>_seed<seed>_runs.csv` (default `results_dir`: `~/social_nav_benchmark/results`, created if missing), with the columns `run_id`, `seed`, `approach`, `scenario`, `start_index`, `goal_index`, `start_x`, `start_y`, `goal_x`, `goal_y`, `reported_success` (the stack's own report), `outcome` (`success`, `false_report` or `timeout`), `final_distance_to_goal` (ground truth, m), `erase_map_subscribers` (nodes listening to the map erase), `sim_duration` and `wall_duration` (simulated and wall-clock seconds from the goal to the end of the run) and `wall_reset_overhead` (wall-clock seconds from the end of the previous run to this goal, empty for the first run). Its rows are in the same order as the metrics rows of the same session.

## Batch runs and timing

The `scripts` folder of this package has three tools for long, unattended benchmarks. Run them from this package's folder, in a terminal where the workspace is sourced.

### `run_batch.sh`: one unattended session

```bash
scripts/run_batch.sh <nav_stack> <version> <n_runs> [seed=0] [domain_id=11] [max_run_time=180.0] [robot=stretch] [launch_arg:=value ...]
```

It runs `benchmark.launch.py` headless for `n_runs` runs and stops the whole launch, Gazebo included, once the manager has printed its summary. Further arguments go to the launch file, for example `scenario_pose_file:=<file>`.

- The run log and the metrics go to `$RESULTS_DIR` (default `~/social_nav_benchmark/results`). The console output, without the planners' per-cycle messages, goes to `$LOG_DIR/<nav_stack>_<version>_seed<seed>.log` (default `$RESULTS_DIR/logs`).
- If the launch stops before the last run, for example because a required node of the navigation stack crashed, the session is relaunched from the next run, up to 30 times. The seeded schedule keeps the same queries, and a run cut off by the crash has no row in the run log, so it is run again.
- A session that publishes no goal within 10 minutes, or then ends no run within 30 × `max_run_time` (at least 30 minutes), is treated as stalled and relaunched in the same way.
- Sessions with different `domain_id` values can run at the same time, since Gazebo transport is kept on the loopback interface. On a laptop, two sessions roughly halve the real-time factor of each.

### `relaunch_timing.sh`: the cost of restarting the simulator

```bash
scripts/relaunch_timing.sh <nav_stack> <version> [n=5] [domain_id=21] [robot=stretch]
```

It launches the benchmark `n` times and prints, for each launch, the seconds from `ros2 launch` until the first goal is published, and from `Ctrl+C` until every process, Gazebo included, has exited. This is what restarting the simulator for every run would cost. Compare it with `wall_reset_overhead` in the run log, the cost of the reset between runs. Both include `goal_publish_delay`. Run it on an otherwise idle machine. A launch that publishes no goal within 300 s is reported and retried, up to 3 times in a row.

### `summarize_runs.py`: one row per session

```bash
scripts/summarize_runs.py [results_dir=~/social_nav_benchmark/results]
```

It prints a Markdown table with one row per run log in `results_dir`: success rate, false reports, timeouts, time to goal of the successful runs (simulated seconds), people and object collisions and SII per run (mean ± standard deviation), real-time factor (simulated over wall-clock time of the runs) and reset time between runs (wall-clock seconds). Metrics rows saved by a launch that stopped during a run are recognised by their duration and left out.

### Example batch

SMF and PSMM ran 20 runs each in the small house and 6 each in the hospital, every ordered pair of positions once, on a 2021 laptop (Intel Core i9-11900H, 8 cores, 16 GB RAM, Ubuntu 24.04), headless, with Gazebo rendering on the integrated GPU (the NVIDIA GPU was not used). The two small-house sessions ran at the same time, the hospital sessions one after the other:

```bash
cd ~/ros2_ws/src/social_nav_benchmark
export RESULTS_DIR=~/social_nav_benchmark/batch
scripts/run_batch.sh smf small_house 20 0 11 120.0 &
scripts/run_batch.sh psmm small_house 20 0 12 120.0
wait
POSES=$PWD/config/scenarios_poses/scenario_hospital_short.yaml
scripts/run_batch.sh psmm hospital 6 0 12 180.0 stretch scenario_pose_file:=$POSES
scripts/run_batch.sh smf hospital 6 0 11 180.0 stretch scenario_pose_file:=$POSES
scripts/relaunch_timing.sh smf small_house 5
scripts/relaunch_timing.sh smf hospital 3
scripts/summarize_runs.py $RESULTS_DIR
```

| Session | Runs | Success | False reports | Timeouts | Time to goal (simulated s) | People collisions per run | Object collisions per run | SII | Real-time factor | Reset between runs (wall s) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PSMM, small house | 20 | 85% (17/20) | 0 | 3 | 30.42 ± 16.78 | 0.00 | 0.10 ± 0.31 | 0.07 ± 0.06 | 0.22 | 38.13 ± 1.58 |
| SMF, small house | 20 | 65% (13/20) | 0 | 7 | 59.88 ± 21.21 | 0.15 ± 0.37 | 0.05 ± 0.22 | 0.06 ± 0.06 | 0.22 | 40.21 ± 5.93 |
| PSMM, hospital | 6 | 100% (6/6) | 0 | 0 | 15.42 ± 3.31 | 0.00 | 0.00 | 0.05 ± 0.06 | 0.16 | 58.41 ± 2.09 |
| SMF, hospital | 6 | 100% (6/6) | 0 | 0 | 39.85 ± 5.26 | 0.00 | 0.00 | 0.03 ± 0.02 | 0.16 | 64.07 ± 0.80 |

Relaunching instead took 60.8 ± 22.4 s to the first goal and 11.8 s to shut down in the small house, and 77.9 ± 0.5 s and 6.0 s in the hospital. The reset between runs therefore cost about half of a relaunch in the small house (38 s against 73 s) and about three quarters in the hospital (61 s against 84 s), and it kept the crowd walking. Each hospital session was relaunched once by `run_batch.sh`: PSMM's when Gazebo stalled before the first goal, and SMF's when its mapper crashed during run 2, which was then run again.

## More documentation

- [Configuration](docs/configuration.md) — every argument of `benchmark.launch.py` and every benchmark manager parameter, with defaults.
- [Adding a navigation stack](docs/adding-a-nav-stack.md) — the topic and service contract a stack must meet, and the launch and config files to add.
- [Troubleshooting](docs/troubleshooting.md) — the failures you are most likely to hit on a first run.
