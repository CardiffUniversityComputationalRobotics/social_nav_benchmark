# Configuration

Every argument of `benchmark.launch.py`, every parameter of the benchmark manager, and how the two relate. See the [README](../README.md) for installation and a first run.

## Launch arguments

Arguments of `benchmark.launch.py`:

| Argument | Default | Description |
| --- | --- | --- |
| `nav_stack` | `kino_smf` | Navigation stack to benchmark. See [Navigation stacks](../README.md#navigation-stacks). |
| `version` | value of `scenario` | World, map, PedSim scene and default pose file. |
| `scenario` | `small_house` | Deprecated alias for `version`. |
| `robot` | `stretch` | Robot to simulate, i.e. `social_nav_sims/launch/robots/<robot>.launch.py`. |
| `robot_entity_name` | value of `robot` | Gazebo model name used in respawn requests. Set to `turtlebot3_waffle` for `robot:=turtlebot3`. |
| `max_n_runs` | `150` | Number of runs. |
| `max_run_time` | `600.0` | Timeout of each run, in seconds. |
| `scenario_pose_file` | `config/scenarios_poses/scenario_<version>.yaml` | Start/goal pose list. |
| `metrics_config_file` | `config/nav_stacks/<nav_stack>_nav_stack/<nav_stack>_metrics.yaml` | Metrics recorder parameters. |
| `benchmark_config_file` | `config/benchmark_manager.yaml` | Benchmark manager parameters. |
| `respawn_service_name` | `/respawn_robot` | Service used to move the robot between runs. |
| `respawn_delay_after_goal` | `0.5` | Delay between the end-of-run map erase and the respawn. |
| `erase_map_delay_after_respawn` | `0.5` | Delay between the respawn and the following map erase. |
| `seed` | `0` | Order of the start/goal schedule and random draws of the crowd (forwarded to PedSim). Saved in the run log. |
| `first_run` | `1` | Run to start from. With `max_n_runs:=1` it repeats the query of one run. |
| `results_dir` | `~/social_nav_benchmark/results` | Folder of the run log and the metrics file, created if missing. |
| `goal_tolerance` | `0.5` | A reported success only counts if the ground-truth position of the robot is within this distance (m) of the goal. |

`max_run_time`, `respawn_delay_after_goal`, `erase_map_delay_after_respawn` and `goal_tolerance` are doubles and launch values are parsed with YAML rules, so they must be written with a decimal point. `max_run_time:=600` makes the node exit with `InvalidParameterTypeException: ... of type 'INTEGER', expecting type 'DOUBLE'`, whereas `max_run_time:=600.0` is correct.

The selected nav stack declares its own arguments, normally `mapping_config_file`, `planning_config_file`, `control_config_file` and `grid_map_viz_config_file`, each defaulting to the matching file in `config/nav_stacks/<nav_stack>_nav_stack/`.

Arguments of the included `social_nav_sims` launch files are forwarded too, even though they are not declared here:

| Argument | Default | Description |
| --- | --- | --- |
| `use_rviz` | `false` | Start RViz. |
| `use_gazebo_gui` | `True` | `False` runs Gazebo headless. |
| `x_pose`, `y_pose` | `0.0`, `0.0` (`9.0` in the hospital) | Initial spawn position. The robot is then moved to the start pose of each run. |
| `enable_odom_tf` | `true` | Let the simulation publish `odom`→`base_footprint`. |
| `pedsim_launch_delay` | `10.0` | Seconds to wait before starting PedSim. |
| `pedsim_scene_file` | `scenarios/<version>_case1.xml` | PedSim scene. |
| `pedsim_config_file` | `config/agents_params.yaml` | PedSim parameters. |
| `drive_system` | `gz_sim_velocity_control_system` | Stretch only: `diff_drive` for wheel odometry on `/odom`. |

`run_pedsim_tf2`, `gz_args`, `scene_file` and `config_file` cannot be overridden this way — `scenario_sim.launch.py` sets them internally. `ros2 launch social_nav_benchmark benchmark.launch.py --show-args` lists what is actually reachable.

## Benchmark manager parameters

Everything in `config/benchmark_manager.yaml` that has no launch argument can only be changed by editing that file, or by pointing `benchmark_config_file` at a copy.

| Parameter | Code default | Shipped YAML | Launch argument | Description |
| --- | --- | --- | --- | --- |
| `max_run_time` | `600.0` | `600.0` | yes | Run timeout in seconds. |
| `max_n_runs` | `150` | `150` | yes | Number of runs. |
| `robot` | `stretch` | `stretch` | via `robot_entity_name` | Gazebo model name for respawn requests. |
| `scenario_pose_file` | `""` | `""` | yes | Pose list. Required, since the node raises if it is empty. |
| `respawn_service_name` | `/respawn_robot` | `/respawn_robot` | yes | Respawn service. |
| `respawn_delay_after_goal` | `0.5` | `0.5` | yes | Delay before respawning. |
| `erase_map_delay_after_respawn` | `0.5` | `0.5` | yes | Delay before the post-respawn map erase. |
| `goal_reached_topic` | `/goal_reached` | `/goal_reached` | no | Topic the stack uses to report success. |
| `stop_motion_topic` | `/stop_motion` | not set | no | Topic that holds the stack stopped during a reset. |
| `erase_map_topic` | `/smf_move_base_mapper/erase_map` | `/erase_map` | no | Map erase request topic. |
| `goal_publish_delay` | `10.0` | `10.0` | no | Delay between a successful respawn and the next goal. |
| `reset_retry_period` | `5.0` | `20.0` | no | Retry period while the respawn service is unavailable. |
| `respawn_request_timeout` | `2.0` | `10.0` | no | Timeout of one respawn request. |
| `use_sim_time` | `false` | `true` | no | Use the simulation clock. |
| `seed` | `0` | `0` | yes | Seed of the start/goal schedule. |
| `first_run` | `1` | not set | yes | Run to start from. It selects the schedule entry and the `run_id`. |
| `run_log_file` | `""` (no log) | not set | via `results_dir` | File the conditions of each run are appended to. |
| `approach` | `""` | not set | via `nav_stack` | Approach name written to the run log. |
| `scenario` | `""` | not set | via `version` | Scenario name written to the run log. |
| `goal_tolerance` | `0.5` | `0.5` | yes | Distance (m) between the ground-truth position and the goal within which a reported success counts. |
| `odom_topic` | `/odom_groundtruth` | `/odom_groundtruth` | no | Ground-truth odometry used for the success check. |

The startup delay before the manager starts is fixed in `benchmark.launch.py` and is not a parameter, and neither are the per-node delays inside each nav stack's drive launch file.
