#! /usr/bin/env python3

import rospy
import actionlib
import time
from esc_move_base_msgs.msg import Goto2DAction, Goto2DGoal
from sensor_msgs.msg import PointCloud2
from std_msgs.msg import Bool


def esc_nav_stack_client():

    time.sleep(10)
    client = actionlib.SimpleActionClient("/esc_goto_action", Goto2DAction)

    goal_av_pub = rospy.Publisher("/goal_available", Bool, queue_size=1)

    # Waits until the action server has started up and started
    # listening for goals.
    client.wait_for_server()

    # Creates a goal to send to the action server.
    goal = Goto2DGoal()

    x_goal = rospy.get_param("~x_goal", "0")
    y_goal = rospy.get_param("~y_goal", "0")

    goal.goal.x = float(x_goal)
    goal.goal.y = float(y_goal)

    # Sends the goal to the action server.
    client.send_goal(goal)
    goal_av_pub.publish(True)

    # Waits for the server to finish performing the action.
    client.wait_for_result()

    # Prints out the result of executing the action
    return client.get_result()  # A FibonacciResult


if __name__ == "__main__":
    try:
        # Initializes a rospy node so that the SimpleActionClient can
        # publish and subscribe over ROS.
        rospy.init_node("esc_nav_stack_client_py")
        rospy.wait_for_message("/camera/depth/color/points", PointCloud2)
        result = esc_nav_stack_client()
    except rospy.ROSInterruptException:
        print("program interrupted before completion")
