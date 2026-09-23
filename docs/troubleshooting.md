# Troubleshooting

Symptoms you are likely to hit on a first run. See the [README](../README.md) for installation and a first run.

**`FileNotFoundError` from `metrics_recorder_node` at the end of every run.** `<csv_dir>/<approach_name>` does not exist. Create it, or point `csv_dir` somewhere else.

**`InvalidParameterTypeException ... expecting type 'DOUBLE'`.** A float launch argument was passed without a decimal point. Use `max_run_time:=600.0`.

**`Waiting for respawn service /respawn_robot ...` forever.** The simulation is not up yet, which is normal while it starts. If it never stops, the robot launch failed — check that the robot's packages are in the workspace.

**`Respawn service /respawn_robot rejected the request for <name>`.** `robot_entity_name` does not match the model in Gazebo. `gz model --list` shows the real names; the TurtleBot3 model is `turtlebot3_waffle`.

**The robot never moves and the map stays empty.** The mapper is looking up sensor frames that do not exist for this robot. The shipped mapping configs use the Stretch frames `stretch/link_laser/lidar` and `camera_link_optical`; the TurtleBot3 uses `base_scan` and `camera_depth_frame`, which is what `smf_move_base_mapping_turtlebot3.yaml` sets.

**Nothing happens for a while after launching.** Expected — see [How a benchmark run works](../README.md#how-a-benchmark-run-works). Note that `max_run_time`, `goal_publish_delay` and `reset_retry_period` are counted in simulation time, which runs slower than wall-clock time on a loaded machine.

**The launch does not exit after the last run.** Only the benchmark manager exits; press `Ctrl+C` to stop the rest.
