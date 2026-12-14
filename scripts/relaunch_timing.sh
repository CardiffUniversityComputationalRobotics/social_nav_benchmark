#!/bin/bash
if [ $# -lt 2 ]; then
  echo "usage: relaunch_timing.sh <nav_stack> <version> [n=5] [domain_id=21] [robot=stretch]"
  exit 1
fi
STACK=$1; VERSION=$2; N=${3:-5}; DOMAIN=${4:-21}; ROBOT=${5:-stretch}
export ROS_DOMAIN_ID=$DOMAIN GZ_PARTITION=relaunch_$DOMAIN GZ_IP=127.0.0.1 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
EXTRA=()
[ "$ROBOT" = turtlebot3 ] && EXTRA=(robot_entity_name:=turtlebot3_waffle
  mapping_config_file:=$(ros2 pkg prefix --share social_nav_benchmark)/config/nav_stacks/smf_nav_stack/smf_move_base_mapping_turtlebot3.yaml)
RESULTS=$(mktemp -d)

PID=""
stop_launch() {
  [ -n "$PID" ] || return 0
  kill -INT -- -$PID 2>/dev/null
  wait $PID 2>/dev/null
  for i in $(seq 1 60); do kill -0 -- -$PID 2>/dev/null || break; sleep 0.5; done
  kill -KILL -- -$PID 2>/dev/null
  PID=""
}
trap 'stop_launch; rm -rf "$RESULTS"' EXIT
trap 'exit 130' INT TERM

UPS=""; DOWNS=""; done_n=0; fails=0
while [ $done_n -lt "$N" ]; do
  LOG=$(mktemp)
  START=$(date +%s.%N); SECONDS=0
  setsid ros2 launch social_nav_benchmark benchmark.launch.py nav_stack:=$STACK version:=$VERSION robot:=$ROBOT \
    max_n_runs:=1 max_run_time:=30.0 use_gazebo_gui:=False results_dir:=$RESULTS "${EXTRA[@]}" > "$LOG" 2>&1 &
  PID=$!
  until grep -qi "published goal" "$LOG" || ! kill -0 $PID 2>/dev/null || [ $SECONDS -gt 300 ]; do sleep 0.2; done
  if ! grep -qi "published goal" "$LOG"; then
    fails=$((fails + 1))
    echo "attempt failed: the launch stopped (or took over 300 s) before its first goal. Log kept at $LOG"
    stop_launch
    [ $fails -ge 3 ] && { echo "3 failed attempts in a row, giving up"; break; }
    continue
  fi
  END=$(date +%s.%N)
  stop_launch
  DOWN=$(date +%s.%N)
  done_n=$((done_n + 1)); fails=0
  UP=$(awk "BEGIN{printf \"%.1f\", $END - $START}"); OFF=$(awk "BEGIN{printf \"%.1f\", $DOWN - $END}")
  echo "relaunch $done_n: $UP s to first goal, $OFF s to shut down"
  UPS="$UPS $UP"; DOWNS="$DOWNS $OFF"
  rm -f "$LOG"
done
[ -n "$UPS" ] && echo "$UPS" | awk '{for(i=1;i<=NF;i++){s+=$i;q+=$i*$i}; m=s/NF; v=q/NF-m*m; if(v<0)v=0; printf "start-up: mean %.1f s, sd %.1f s (n=%d)\n", m, sqrt(v), NF}'
[ -n "$DOWNS" ] && echo "$DOWNS" | awk '{for(i=1;i<=NF;i++)s+=$i; printf "shut-down: mean %.1f s\n", s/NF}'
