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
- [Configuration](docs/configuration.md) — every launch argument and benchmark manager parameter
- [Adding a navigation stack](docs/adding-a-nav-stack.md) — the topic and service contract, and the files to add
- [Troubleshooting](docs/troubleshooting.md)

## How a benchmark run works

`benchmark.launch.py` starts the simulation, the metrics recorder and the chosen navigation stack, then starts `benchmark_manager`. The manager loops `max_n_runs` times over this cycle:

1. Respawn the robot at a random start pose from the scenario pose file, through `/respawn_robot`.
2. Publish a zero `cmd_vel` and request the mapper to erase its map.
3. Wait `goal_publish_delay`, then publish `/goal_pose` and `/goal_available: true`.
4. End the run when the stack publishes `/goal_reached: true`, or when `max_run_time` elapses.
5. Publish `/goal_available: false`, `/stop_motion: true` and `/save_metrics: true`, so the recorder appends the row.
6. Erase the map again and go back to step 1 with a new start/goal pair.

Start and goal are drawn at random from the same pose list and are always different from each other.

The nodes come up on staggered timers so that the simulation is ready before the navigation stack attaches to it, so expect a startup delay before anything moves. The manager then waits for `/respawn_robot` to appear, retrying every `reset_retry_period`, and publishes the first goal `goal_publish_delay` after the first successful respawn. Both are counted in simulation time.

## Requirements

- ROS 2 Jazzy on Ubuntu 24.04, and Gazebo Harmonic through `ros_gz`.
- The source packages listed under [Installation](#installation). Everything else, `grid_map_visualization` included, is resolved by `rosdep`.

Only the `dwb` stack needs one more apt package, which `package.xml` does not declare because no other stack uses it:

```bash
sudo apt install ros-jazzy-nav2-bringup
```

## Installation

All packages go into one colcon workspace. Branch names matter — several of these repositories still have a Humble-era default branch, and cloning without `-b` gets the wrong code.

```bash
source /opt/ros/jazzy/setup.bash
mkdir -p ~/ros2_ws/src && cd ~/ros2_ws/src

git clone -b jazzy https://github.com/CardiffUniversityComputationalRobotics/social_nav_benchmark.git
git clone -b jazzy https://github.com/CardiffUniversityComputationalRobotics/social_nav_sims.git
git clone -b jazzy https://github.com/CardiffUniversityComputationalRobotics/social_nav_metrics.git
git clone -b jazzy https://github.com/CardiffUniversityComputationalRobotics/pedsim_ros.git
git clone https://github.com/CardiffUniversityComputationalRobotics/cucr_worlds.git
```

| Repository | Branch | Packages it provides |
| --- | --- | --- |
| `social_nav_benchmark` | `jazzy` | this package |
| `social_nav_sims` | `jazzy` | `social_nav_sims` |
| `social_nav_metrics` | `jazzy` | `social_nav_metrics` |
| `pedsim_ros` | `jazzy` | `pedsim`, `pedsim_msgs`, `pedsim_srvs`, `pedsim_utils`, `pedsim_simulator`, `pedsim_visualizer`, `pedsim_tf2`, `pedsim_gz_plugin`, `pedsim_rviz_plugin` |
| `cucr_worlds` | default (`gz_humble`) | `cucr_worlds_bookstore`, `cucr_worlds_hospital`, `cucr_worlds_house_museum`, `cucr_worlds_museum`, `cucr_worlds_office`, `cucr_worlds_small_house`, `cucr_worlds_small_warehouse` |

`cucr_worlds` ships only worlds, models, meshes and maps, which are distro independent. Its branch is named `gz_humble` for historical reasons and it has no `jazzy` branch; that branch is the one targeting Gazebo Harmonic and it is what this benchmark uses.

### Navigation stack: `smf_move_base`

The stack benchmarked by `nav_stack:=smf` is [`social-multi-fed-nav-stack`](https://github.com/CardiffUniversityComputationalRobotics/social-multi-fed-nav-stack). It has no `jazzy` branch; the `humble-devel` branch is pure ROS 2 and builds and runs on Jazzy.

```bash
cd ~/ros2_ws/src
git clone -b humble-devel https://github.com/CardiffUniversityComputationalRobotics/social-multi-fed-nav-stack.git
```

It provides `smf_move_base_msgs`, `smf_move_base_mapping`, `smf_move_base_planning` and `smf_move_base_control`. Its dependencies — OMPL, `grid_map`, OctoMap, `pcl_ros`, `laser_geometry` — are all apt packages that `rosdep` resolves, plus `pedsim_msgs`, which is already in the workspace. See that repository's README for its parameters and node interfaces.

The other stacks are covered under [Navigation stacks](#navigation-stacks).

### Robot: TurtleBot3 or Stretch RE1

The simulation is robot agnostic and the robot model lives in its own packages.

**TurtleBot3 Waffle** needs no extra cloning — `ros-jazzy-nav2-minimal-tb3-sim` and `ros-jazzy-turtlebot3-description` come from rosdep. This is the quickest way to get a benchmark running.

**Stretch RE1** needs three more repositories. They contain twelve identically named packages between them, so cloning both whole into `src` makes colcon refuse to build; clone them outside the workspace and symlink only the four packages that are needed:

```bash
mkdir -p ~/ros2_repos && cd ~/ros2_repos
git clone -b gz-humble https://github.com/CardiffUniversityComputationalRobotics/stretch_ros2.git
git clone https://github.com/CardiffUniversityComputationalRobotics/cucr_stretch_ros2.git
git clone https://github.com/CardiffUniversityComputationalRobotics/link_velocity_plugin.git

cd ~/ros2_ws/src
ln -s ~/ros2_repos/stretch_ros2/stretch_gz_sim .
ln -s ~/ros2_repos/cucr_stretch_ros2/stretch_description .
ln -s ~/ros2_repos/cucr_stretch_ros2/stretch_core .
ln -s ~/ros2_repos/cucr_stretch_ros2/hello_helpers .
ln -s ~/ros2_repos/link_velocity_plugin .
```

Keep `stretch_ros2` on `gz-humble`. Its `jazzy` branch renames the model to `stretch_sim_re1.sdf` and drives it with `gz_ros2_control`, which `social_nav_sims/launch/robots/stretch.launch.py` does not support. `link_velocity_plugin` is required because it provides the default drive system. Details are in [`social_nav_sims/docs/stretch.md`](https://github.com/CardiffUniversityComputationalRobotics/social_nav_sims/blob/jazzy/docs/stretch.md).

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

Create the results directory first. The metrics recorder appends to `<csv_dir>/<approach_name>/<csv_name>` and does **not** create the directory; if it is missing, `metrics_recorder_node` raises a `FileNotFoundError` at the end of every run. The shipped configs use `/tmp/social_nav_benchmark/results`:

```bash
mkdir -p /tmp/social_nav_benchmark/results/smf_planner
```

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
[benchmark_manager_node] Published goal pose (x, y)
[metrics_recorder_node]  Metrics for test saved.
[metrics_recorder_node]  Metrics saved after /save_metrics request. Waiting for a new goal.
```

`Waiting for respawn service /respawn_robot before relocating ...` before the respawn line is normal; the manager retries until the simulation is up.

After the second run the manager prints its completion banner:

```text
--------Benchmark has finished------------
```

The manager then exits, but the simulation, the nav stack and the recorder keep running — press `Ctrl+C` to bring the launch down. Check the result:

```bash
cat /tmp/social_nav_benchmark/results/smf_planner/*.csv
```

You should have a header row and two data rows. `social_nav_metrics` documents what every column means.

The shipped `csv_name` values are leftovers from past experiments, so set `csv_name` and `approach_name` in the stack's metrics config to something meaningful before a real benchmark — rows are appended, and two different experiments writing to the same file are hard to separate afterwards.

## Navigation stacks

`nav_stack:=<name>` selects `launch/nav_stacks/<name>_nav_stack/<name>_nav_stack_drive.launch.py` and, by default, the matching metrics config `config/nav_stacks/<name>_nav_stack/<name>_metrics.yaml`.

These run with the packages listed in [Installation](#installation) plus their own repository:

| `nav_stack` | Also needs | Repository |
| --- | --- | --- |
| `smf` | `smf_move_base_mapping`, `smf_move_base_planning`, `smf_move_base_control` | [social-multi-fed-nav-stack](https://github.com/CardiffUniversityComputationalRobotics/social-multi-fed-nav-stack) (`humble-devel`) |
| `esc` | `esc_move_base_mapping`, `esc_move_base_planning`, `esc_move_base_control` | [esc-nav-stack](https://github.com/CardiffUniversityComputationalRobotics/esc-nav-stack) (`humble-devel`) |
| `psmm` | `psmm_drive`, plus `esc_move_base_mapping` and `esc_move_base_planning` | [psmm_drive](https://github.com/CardiffUniversityComputationalRobotics/psmm_drive) (`humble-devel`) |
| `sfm` | `sfm_diff_drive`, plus `esc_move_base_mapping` and `esc_move_base_planning` | [sfm_diff_drive](https://github.com/CardiffUniversityComputationalRobotics/sfm_diff_drive) (`humble-devel`) |

The remaining directories under `launch/nav_stacks/` need packages that are not yet available in the [CardiffUniversityComputationalRobotics](https://github.com/CardiffUniversityComputationalRobotics) GitHub organisation, so they cannot be run from a fresh install. They will be released later; some of these stacks, such as `tidup`, are part of research papers, which is why they are not public yet:

| `nav_stack` | Missing package |
| --- | --- |
| `kino_smf` | `kino_smf_move_base_mapping`, `kino_smf_move_base_planning`, `kino_smf_move_base_control` |
| `tidup` | `tidup_move_base_mapping`, `tidup_move_base_planning`, `tidup_move_base_control`, `human_traj_predictor`, `people_prediction` |
| `cadrl` | `cadrl_ros` |
| `drlvo` | `drl_vo` |
| `hateb` | `hateb_local_planner`, `human_traj_predictor`, `people_prediction` |
| `navistar` | `san_navistar_ros2` |
| `crowdsurfer` | `crowdsurfer_ros` |
| `dr_mpc` | `dr_mpc_ros` |
| `sicnav` | `sicnav_ros` |
| `tdp` | `tdp_nav`, `people_prediction` |

`crowdsurfer`, `dr_mpc` and `sicnav` also import their upstream code from a checkout named in their params file (`crowdsurfer_path`, `dr_mpc_path`, `sicnav_path`), and `sicnav` needs acados v0.2.6, passed as the `acados_dir` launch argument (default `$HOME/acados`). Those params, like the model paths in the `tidup` and `kino_smf` planning configs, ship as `/path/to/...` placeholders, so set them before a run.

`kino_smf` is still the default value of the `nav_stack` argument, so every benchmark command has to pass `nav_stack:=` explicitly unless those packages are in the workspace.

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

Output paths come from the metrics config of the selected stack, `config/nav_stacks/<nav_stack>_nav_stack/<nav_stack>_metrics.yaml`:

```yaml
csv_dir: "/tmp/social_nav_benchmark/results"
approach_name: "smf_planner"
csv_name: "16_09_smf_office.csv"
```

The file is `<csv_dir>/<approach_name>/<csv_name>` and rows are appended, so successive benchmarks add to the same file and the run counter continues. `<csv_dir>/<approach_name>` must exist beforehand.

`results/cadrl_planner/result_example.csv` in this repository is an example of the output format. The columns and their units are documented in `social_nav_metrics`.

## More documentation

- [Configuration](docs/configuration.md) — every argument of `benchmark.launch.py` and every benchmark manager parameter, with defaults.
- [Adding a navigation stack](docs/adding-a-nav-stack.md) — the topic and service contract a stack must meet, and the launch and config files to add.
- [Troubleshooting](docs/troubleshooting.md) — the failures you are most likely to hit on a first run.
