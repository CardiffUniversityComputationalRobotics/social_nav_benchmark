#!/bin/bash
for i in $(seq 1 115)
do
    echo "========================================================\n"
    echo "This is the $i th run\n"
    echo "========================================================\n"
    python3 /home/${USER}/ros/noetic/system/src/social_nav_benchmark/scripts/smf_sst_nav_stack/smf_sst_nav_stack_tests_launcher.py
    killall -9 gzserver gzclient
done
