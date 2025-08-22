#!/bin/bash
for i in $(seq 1 230)
do
    echo "========================================================\n"
    echo "This is the $i th run\n"
    echo "========================================================\n"
    python3 /home/${USER}/ros/humble/system/src/social_nav_benchmark/social_nav_benchmark/tidup_nav_stack/tidup_nav_stack_tests_launcher.py
    killall -9 gzserver gzclient tidup_move_base_mapper ros2 tidup_move_base_planner
done
