#! /usr/bin/env python3

import rospy
import actionlib
import time
from smf_move_base_msgs.msg import Goto2DAction, Goto2DGoal
from sensor_msgs.msg import PointCloud2
from std_msgs.msg import Bool
from geometry_msgs.msg import PoseStamped


def smf_nav_stack_client():
    time.sleep(40)
    client = actionlib.SimpleActionClient("/smf_goto_action", Goto2DAction)

    goal_av_pub = rospy.Publisher("/goal_available", Bool, queue_size=1)
    goal_controller = rospy.Publisher(
        "/smf_move_base_planner/query_goal", PoseStamped, queue_size=1
    )

    # Waits until the action server has started up and started
    # listening for goals.
    client.wait_for_server()

    # Creates a goal to send to the action server.
    goal = Goto2DGoal()

    x_goal = rospy.get_param("~x_goal", "0")
    y_goal = rospy.get_param("~y_goal", "0")

    goal.goal.x = float(x_goal)
    goal.goal.y = float(y_goal)

    goal_msg = PoseStamped()
    goal_msg.pose.position.x = x_goal
    goal_msg.pose.position.y = y_goal

    goal_msg.pose.orientation.x = 0
    goal_msg.pose.orientation.y = 0
    goal_msg.pose.orientation.z = 0
    goal_msg.pose.orientation.w = 1

    goal_controller.publish(goal_msg)

    # Sends the goal to the action server.
    client.send_goal(goal)
    goal_av_pub.publish(True)

    while not rospy.is_shutdown():
        goal_controller.publish(goal_msg)
        time.sleep(5)

    # Waits for the server to finish performing the action.
    client.wait_for_result()

    # Prints out the result of executing the action
    return client.get_result()  # A FibonacciResult


if __name__ == "__main__":
    try:
        # Initializes a rospy node so that the SimpleActionClient can
        # publish and subscribe over ROS.
        rospy.init_node("smf_nav_stack_client_py")
        # rospy.wait_for_message("/camera/depth/color/points", PointCloud2)
        result = smf_nav_stack_client()
    except rospy.ROSInterruptException:
        print("program interrupted before completion")
