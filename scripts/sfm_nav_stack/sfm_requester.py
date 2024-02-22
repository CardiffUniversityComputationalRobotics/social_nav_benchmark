#! /usr/bin/env python3

import rospy
import actionlib
import time
from sfm_diff_drive.msg import SFMDriveAction, SFMDriveGoal
from move_base_msgs.msg import MoveBaseAction, MoveBaseGoal


def sfm_drive_client():

    time.sleep(10)
    sfm_client = actionlib.SimpleActionClient("sfm_drive_node", SFMDriveAction)

    dwa_client = actionlib.SimpleActionClient("move_base", MoveBaseAction)

    sfm_client.wait_for_server()

    x_goal = rospy.get_param("~x_goal", "0")
    y_goal = rospy.get_param("~y_goal", "0")

    dwa_client.wait_for_server()

    dwa_goal = MoveBaseGoal()
    dwa_goal.target_pose.header.frame_id = "map"
    dwa_goal.target_pose.header.stamp = rospy.Time.now()
    dwa_goal.target_pose.pose.position.x = float(x_goal)
    dwa_goal.target_pose.pose.position.y = float(y_goal)
    dwa_goal.target_pose.pose.orientation.w = 1.0

    dwa_client.send_goal(dwa_goal)
    time.sleep(3)

    goal = SFMDriveGoal()

    goal.goal.x = float(x_goal)
    goal.goal.y = float(y_goal)

    sfm_client.send_goal(goal)

    while True:
        dwa_client.send_goal(dwa_goal)
        rospy.sleep(0.5)

    sfm_client.wait_for_result()

    # Prints out the result of executing the action
    return sfm_client.get_result()  # A FibonacciResult


if __name__ == "__main__":
    try:
        # Initializes a rospy node so that the SimpleActionClient can
        # publish and subscribe over ROS.
        rospy.init_node("sfm_drive_client_py")
        result = sfm_drive_client()
    except rospy.ROSInterruptException:
        print("program interrupted before completion")
