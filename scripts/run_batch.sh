#!/bin/bash
if [ $# -lt 3 ]; then
  echo "usage: run_batch.sh <nav_stack> <version> <n_runs> [seed=0] [domain_id=11] [max_run_time=180.0] [robot=stretch] [launch_arg:=value ...]"
  exit 1
fi
STACK=$1; VERSION=$2; RUNS=$3; SEED=${4:-0}; DOMAIN=${5:-11}; TMAX=${6:-180.0}; ROBOT=${7:-stretch}
RESULTS_DIR=${RESULTS_DIR:-$HOME/social_nav_benchmark/results}
LOG_DIR=${LOG_DIR:-$RESULTS_DIR/logs}
export ROS_DOMAIN_ID=$DOMAIN GZ_PARTITION=bench_$DOMAIN GZ_IP=127.0.0.1 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
EXTRA=()
if [ "$ROBOT" = turtlebot3 ]; then
  [ "$STACK" = smf ] || { echo "turtlebot3 needs a mapping config with its frames for $STACK"; exit 1; }
  EXTRA=(robot_entity_name:=turtlebot3_waffle
         mapping_config_file:=$(ros2 pkg prefix --share social_nav_benchmark)/config/nav_stacks/smf_nav_stack/smf_move_base_mapping_turtlebot3.yaml)
fi
EXTRA+=("${@:8}")
TAG=${STACK}_${VERSION}_seed${SEED}
LOG=$LOG_DIR/$TAG.log
RUNLOG=$RESULTS_DIR/${TAG}_runs.csv
NOISE='Obtained GridMap|requesting the GridMap|\]: goal available|Space information setup was not yet called|sending partial last possible path|Sending grid map data on service|There are no valid initial states|Trimesh-trimesh contach hash table bucket overflow|^\[gazebo-[0-9]+\] *$|^\[smf_move_base_planner-[0-9]+\]( |.\[0m)*$'
mkdir -p "$LOG_DIR"
done_runs() { if [ -e "$RUNLOG" ]; then echo $(( $(wc -l < "$RUNLOG") - 1 )); else echo 0; fi; }

PID=""
stop_session() {
  [ -n "$PID" ] || return 0
  kill -INT -- -$PID 2>/dev/null
  wait $PID 2>/dev/null
  for i in $(seq 1 60); do kill -0 -- -$PID 2>/dev/null || return 0; sleep 0.5; done
  kill -KILL -- -$PID 2>/dev/null
}
trap 'stop_session; exit 130' INT TERM

run_session() {
  echo "=== session start $(date -Is): $STACK $VERSION first_run=$1 runs=$2 seed=$SEED max_run_time=$TMAX" >> "$LOG"
  local start=$(stat -c %s "$LOG")
  setsid ros2 launch social_nav_benchmark benchmark.launch.py nav_stack:=$STACK version:=$VERSION robot:=$ROBOT \
    max_n_runs:=$2 first_run:=$1 max_run_time:=$TMAX seed:=$SEED use_gazebo_gui:=False results_dir:=$RESULTS_DIR \
    "${EXTRA[@]}" > >(grep --line-buffered -v -E "$NOISE" >> "$LOG") 2>&1 &
  PID=$!
  local progress=0 last_progress=$SECONDS n limit
  until tail -c +$((start + 1)) "$LOG" | grep -q "Benchmark finished" || ! kill -0 $PID 2>/dev/null; do
    sleep 5
    n=$(tail -c +$((start + 1)) "$LOG" | grep -c "Run [0-9]*: ")
    if [ "$n" -gt "$progress" ]; then progress=$n; last_progress=$SECONDS; fi
    if [ "$progress" -eq 0 ]; then limit=600; else limit=$((30 * ${TMAX%.*})); [ $limit -lt 1800 ] && limit=1800; fi
    if [ $((SECONDS - last_progress)) -gt $limit ]; then
      echo "$TAG: no progress for $limit s, restarting the session" | tee -a "$LOG"; break
    fi
  done
  sleep 10
  stop_session
  PID=""
}

BEFORE=$(done_runs); TARGET=$((BEFORE + RUNS)); RESTARTS=0
[ "$BEFORE" -gt 0 ] && echo "note: $RUNLOG already has $BEFORE runs, and this session adds $RUNS more"
while [ "$(done_runs)" -lt "$TARGET" ]; do
  DONE=$(done_runs)
  run_session $((DONE + 1)) $((TARGET - DONE))
  if [ "$(done_runs)" -lt "$TARGET" ]; then
    RESTARTS=$((RESTARTS + 1))
    echo "$TAG: stopped early after $(( $(done_runs) - BEFORE )) of $RUNS runs (restart $RESTARTS)" | tee -a "$LOG"
    [ $RESTARTS -ge 30 ] && { echo "$TAG: giving up after 30 restarts, see $LOG"; break; }
  fi
done
echo "$TAG: $(( $(done_runs) - BEFORE )) of $RUNS runs done, $RESTARTS restarts. Run log: $RUNLOG"
