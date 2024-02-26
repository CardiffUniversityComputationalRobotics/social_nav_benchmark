#! /usr/bin/env python3

import rospy
import actionlib
import time
from geometry_msgs.msg import PoseStamped
from sensor_msgs.msg import PointCloud2
from nav_msgs.msg import Odometry, Path
from std_msgs.msg import Bool
import math
from visualization_msgs.msg import MarkerArray, Marker
from move_base_msgs.msg import MoveBaseAction, MoveBaseGoal


class cadrl_nav_stack_client:
    def __init__(self):
        self.waypoints = rospy.get_param("~waypoints", [])

        self.global_plan_topic = rospy.get_param("~goal_path_topic", "")

        self.dwa_client = actionlib.SimpleActionClient("move_base", MoveBaseAction)

        self.x_goal = rospy.get_param("~x_goal", "0")
        self.y_goal = rospy.get_param("~y_goal", "0")

        self.dwa_client.wait_for_server()

        self.dwa_goal = MoveBaseGoal()
        self.dwa_goal.target_pose.header.frame_id = "map"
        self.dwa_goal.target_pose.header.stamp = rospy.Time.now()
        self.dwa_goal.target_pose.pose.position.x = float(self.x_goal)
        self.dwa_goal.target_pose.pose.position.y = float(self.y_goal)
        self.dwa_goal.target_pose.pose.orientation.w = 1.0

        self.dwa_client.send_goal(self.dwa_goal)

        # ! PUBLISHERS
        self.subgoals_pub = rospy.Publisher("/subgoal", PoseStamped, queue_size=5)
        self.result_pub = rospy.Publisher("/cadrl_result", Bool, queue_size=1)
        self.waypoints_pub = rospy.Publisher(
            "/cadrl_waypoints", MarkerArray, queue_size=5
        )
        self.goal_av_pub = rospy.Publisher("/goal_available", Bool, queue_size=1)

        # ! SUBSCRIBER
        self.robot_odom_sub = rospy.Subscriber(
            "/ground_truth", Odometry, self.odom_callback, queue_size=5
        )

        if self.global_plan_topic != "":
            self.global_plan_sub = rospy.Subscriber(
                self.global_plan_topic, Path, self.global_plan_callback, queue_size=1
            )

        self.result_val = False

        self.robot_current_pos = [0, 0]

        self.goal = PoseStamped()

        rospy.on_shutdown(self.on_shutdown)

    def odom_callback(self, msg: Odometry):
        self.robot_current_pos[0] = msg.pose.pose.position.x
        self.robot_current_pos[1] = msg.pose.pose.position.y

    def global_plan_callback(self, msg):
        self.waypoints = []
        if len(msg.poses) > 20:
            for i in range(20, len(msg.poses)):
                self.waypoints.append(
                    [msg.poses[i].pose.position.x, msg.poses[i].pose.position.y]
                )
        else:
            for pose in msg.poses:
                self.waypoints.append([pose.pose.position.x, pose.pose.position.y])

        self.dwa_client.send_goal(self.dwa_goal)

    def on_shutdown(self):
        self.result_pub.publish(self.result_val)

    def run(self):

        time.sleep(10)

        while not rospy.is_shutdown():

            current_distance_dif = math.sqrt(
                (self.waypoints[0][0] - self.robot_current_pos[0]) ** 2
                + (self.waypoints[0][1] - self.robot_current_pos[1]) ** 2
            )
            # print("current distance dif: ", current_distance_dif)
            distance_to_goal = math.sqrt(
                (self.waypoints[-1][0] - self.robot_current_pos[0]) ** 2
                + (self.waypoints[-1][1] - self.robot_current_pos[1]) ** 2
            )

            if len(self.waypoints) > 1 and distance_to_goal > 1.5:

                waypoints_marker = MarkerArray()

                for waypoint in self.waypoints:
                    cur_waypoint = Marker()
                    cur_waypoint.header.frame_id = "map"
                    cur_waypoint.type = cur_waypoint.SPHERE
                    cur_waypoint.action = cur_waypoint.ADD
                    cur_waypoint.pose.position.x = waypoint[0]
                    cur_waypoint.pose.position.y = waypoint[1]
                    cur_waypoint.pose.position.z = 0.2
                    cur_waypoint.scale.x = 0.1
                    cur_waypoint.scale.y = 0.1
                    cur_waypoint.scale.z = 0.1
                    cur_waypoint.color.a = 1.0
                    cur_waypoint.color.r = 0.0
                    cur_waypoint.color.g = 1.0
                    cur_waypoint.color.b = 0.0
                    cur_waypoint.pose.orientation.x = 0
                    cur_waypoint.pose.orientation.y = 0
                    cur_waypoint.pose.orientation.w = 0
                    cur_waypoint.pose.orientation.z = 0

                    waypoints_marker.markers.append(cur_waypoint)

                id = 0
                for m in waypoints_marker.markers:
                    m.id = id
                    id += 1

                self.waypoints_pub.publish(waypoints_marker)
                # print("published waypoints")

                if current_distance_dif < 0.2:
                    self.waypoints.pop(0)

                self.goal.pose.position.x = self.waypoints[0][0]
                self.goal.pose.position.y = self.waypoints[0][1]

                self.goal_av_pub.publish(True)
                self.subgoals_pub.publish(self.goal)

            elif distance_to_goal <= 1.5:
                self.result_val = True
                self.result_pub.publish(self.result_val)

            rospy.sleep(0.1)


if __name__ == "__main__":
    try:
        print("initializing")

        time.sleep(10)

        # Initializes a rospy node so that the SimpleActionClient can
        # publish and subscribe over ROS.
        rospy.init_node("cadrl_nav_stack_client_py")
        rospy.wait_for_message("/camera/depth/color/points", PointCloud2)
        result = cadrl_nav_stack_client()
        result.run()
    except rospy.ROSInterruptException:
        print("program interrupted before completion")
