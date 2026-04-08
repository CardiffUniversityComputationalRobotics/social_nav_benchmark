#!/bin/bash

# Wait for the command topic to be there
until rostopic info /stretch_arm_controller/command > /dev/null 2>&1
do
  echo "Waiting for controllers to be ready..."
  sleep 1.0
done

echo "Lifting arm."
sleep 2.0

rostopic pub --once /stretch_arm_controller/command trajectory_msgs/JointTrajectory "header:
  seq: 0
  stamp:
    secs: 0
    nsecs: 0
  frame_id: ''
joint_names: [joint_lift, joint_arm_l3, joint_arm_l2, joint_arm_l1, joint_arm_l0, joint_wrist_yaw]
points:
- positions: [0.35, 0.0, 0.0, 0.0, 0.0, 3.16]
  velocities: []
  accelerations: []
  effort: []
  time_from_start: {secs: 1, nsecs: 0}" &

wait