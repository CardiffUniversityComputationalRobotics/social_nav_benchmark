# Adding a navigation stack

What a navigation stack has to do to be benchmarkable, and the files to add for a new one. See the [README](../README.md) for installation and a first run, and [configuration.md](configuration.md) for the arguments and parameters mentioned here.

## Topic and service contract

A navigation stack is benchmarkable when it connects to these interfaces, of which `/stop_motion` and `/erase_map` are optional. Names are the values the shipped configs use, and the direction is the benchmark manager's, so your stack does the opposite: it subscribes to what the manager publishes.

| Interface | Direction | Purpose |
| --- | --- | --- |
| `/goal_pose` (`geometry_msgs/PoseStamped`) | published | Goal for the run, in the `map` frame. |
| `/goal_available` (`std_msgs/Bool`) | published | `true` once when the goal is published, `false` while resetting. |
| `/save_metrics` (`std_msgs/Bool`) | published | Tells the recorder to append the row for the finished run. |
| `/stop_motion` (`std_msgs/Bool`) | published | Optional. `true` while resetting, `false` when the goal is published. |
| `/erase_map` (`std_msgs/Bool`) | published | Optional. Asks the mapper to clear its map, before and after each respawn. A stack that keeps no map can ignore it. The manager warns once if nothing subscribes, and the run log records the number of subscribers. |
| `cmd_vel` (`geometry_msgs/TwistStamped`) | published | One zero-velocity message after each respawn. |
| `/goal_reached` (`std_msgs/Bool`) | subscribed | Ends the run. It counts as a success only if the ground-truth position of the robot is within `goal_tolerance` of the goal. |
| `/respawn_robot` (`ros_gz_interfaces/srv/SetEntityPose`) | client | Moves the robot to the next start pose. |

`/goal_available` carries `true` exactly once per run, not continuously, so a consumer must act on the transition. The metrics recorder already does.

The metrics recorder also subscribes to `/odom` (the shipped configs use `/odom_groundtruth`), `/pedsim_simulator/simulated_agents`, `/clock`, and optionally `/smf_num_nodes` for sampling-based planners.

If your stack uses different names, remap them or change its parameter files so they meet these.

## Adding one

For a stack named `my_stack`:

1. Add `launch/nav_stacks/my_stack_nav_stack/my_stack_nav_stack_drive.launch.py`, starting the nodes it needs. Look at `smf_nav_stack_drive.launch.py` as a template: it declares `mapping_config_file`, `planning_config_file`, `control_config_file` and `grid_map_viz_config_file`, and puts each node in a `TimerAction` so the simulation is up first.
2. Add `config/nav_stacks/my_stack_nav_stack/my_stack_metrics.yaml`, with `csv_dir`, `approach_name` and `csv_name`. `benchmark.launch.py` replaces `csv_dir` with `results_dir` and `csv_name` with a name per session, and the directory is created if missing.
3. Add the stack's own parameter files in the same config directory.
4. Wire the stack to the interfaces in [the contract above](#topic-and-service-contract).
5. Run it:

```bash
ros2 launch social_nav_benchmark benchmark.launch.py nav_stack:=my_stack version:=small_house
```

`setup.py` collects `launch/**/*.launch.py` and `config/**/*.yaml` automatically, so new files only need a rebuild.
