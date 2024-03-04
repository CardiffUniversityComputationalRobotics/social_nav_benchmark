#! /usr/bin/env python3

import rospy
import actionlib
import time
from sfm_diff_drive.msg import SFMDriveAction, SFMDriveGoal
from sensor_msgs.msg import PointCloud2
from move_base_msgs.msg import MoveBaseAction, MoveBaseGoal
from std_msgs.msg import Bool


def sfm_drive_client():

    time.sleep(10)
    sfm_client = actionlib.SimpleActionClient("sfm_drive_node", SFMDriveAction)

    dwa_client = actionlib.SimpleActionClient("move_base", MoveBaseAction)
    goal_av_pub = rospy.Publisher("/goal_available", Bool, queue_size=1)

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
    goal_av_pub.publish(True)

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
        time.sleep(10)
        rospy.wait_for_message("/camera/depth/color/points", PointCloud2)
        result = sfm_drive_client()
    except rospy.ROSInterruptException:
        print("program interrupted before completion")
