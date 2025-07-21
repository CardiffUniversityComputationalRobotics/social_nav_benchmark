import rclpy
from rclpy.node import Node
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import Odometry, Path
from std_msgs.msg import Bool
from visualization_msgs.msg import MarkerArray, Marker
import math
import time
from esc_move_base_msgs.msg import Path2D


class NaviSTARNavStackClient(Node):
    def __init__(self):
        super().__init__("navistar_nav_stack_client")

        time.sleep(20)

        self.declare_parameter("waypoints", [])
        self.declare_parameter("goal_path_topic", "/path")
        self.declare_parameter("x_goal", 0.0)
        self.declare_parameter("y_goal", 0.0)

        self.waypoints = (
            self.get_parameter("waypoints").get_parameter_value().double_array_value
        )

        self.global_plan_topic = (
            self.get_parameter("goal_path_topic").get_parameter_value().string_value
        )

        self.x_goal = self.get_parameter("x_goal").get_parameter_value().double_value
        self.y_goal = self.get_parameter("y_goal").get_parameter_value().double_value

        # ! PUBLISHERS
        self.subgoals_pub = self.create_publisher(PoseStamped, "/subgoal", 5)
        self.result_pub = self.create_publisher(Bool, "/goal_reached", 1)
        self.waypoints_pub = self.create_publisher(
            MarkerArray, "/navistar_waypoints", 5
        )
        self.goal_av_pub = self.create_publisher(Bool, "/goal_available", 1)
        self.goal_dwb_pub = self.create_publisher(PoseStamped, "/goal_pose", 1)

        # ! SUBSCRIBER
        self.robot_odom_sub = self.create_subscription(
            Odometry, "/odom", self.odom_callback, 5
        )

        if self.global_plan_topic != "":
            self.global_plan_sub = self.create_subscription(
                Path2D, self.global_plan_topic, self.global_plan_callback, 1
            )

        self.result_val = False
        self.robot_current_pos = [0, 0]
        self.goal = PoseStamped()

        self.get_logger().info("Initialized NaviSTARNavStackClient Node")

        self.dwb_goal_ = PoseStamped()
        self.dwb_goal_.header.frame_id = "map"
        self.dwb_goal_.header.stamp = self.get_clock().now().to_msg()
        self.dwb_goal_.pose.position.x = float(self.x_goal)
        self.dwb_goal_.pose.position.y = float(self.y_goal)
        self.dwb_goal_.pose.orientation.w = 1.0

        self.goal_dwb_pub.publish(self.dwb_goal_)

        self.goal_av_pub.publish(Bool(data=True))

        self.create_timer(1.0, self.run)

    def odom_callback(self, msg: Odometry):
        self.robot_current_pos[0] = msg.pose.pose.position.x
        self.robot_current_pos[1] = msg.pose.pose.position.y

    def global_plan_callback(self, msg: Path2D):
        self.waypoints = []

        if len(msg.waypoints) > 0:

            got_waypoints = msg.waypoints

            got_waypoints.reverse()

            for pos in got_waypoints:
                if (
                    math.sqrt(
                        (pos.x - self.robot_current_pos[0]) ** 2
                        + (pos.y - self.robot_current_pos[1]) ** 2
                    )
                    > 0.6
                ):
                    self.waypoints.append([pos.x, pos.y])
                else:
                    break

            self.waypoints.reverse()

            if not len(self.waypoints) > 0:
                self.waypoints.append(
                    [self.dwb_goal_.pose.position.x, self.dwb_goal_.pose.position.y]
                )

    def on_shutdown(self):
        self.result_pub.publish(Bool(data=self.result_val))

    def run(self):

        # self.goal_dwb_pub.publish(self.dwb_goal_)

        if len(self.waypoints) > 0:
            current_distance_dif = math.sqrt(
                (self.waypoints[0][0] - self.robot_current_pos[0]) ** 2
                + (self.waypoints[0][1] - self.robot_current_pos[1]) ** 2
            )
            # print("current distance dif: ", current_distance_dif)
            distance_to_goal = math.sqrt(
                (self.x_goal - self.robot_current_pos[0]) ** 2
                + (self.y_goal - self.robot_current_pos[1]) ** 2
            )

            if len(self.waypoints) > 1 and distance_to_goal > 0.6:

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
                    cur_waypoint.pose.orientation.x = 0.0
                    cur_waypoint.pose.orientation.y = 0.0
                    cur_waypoint.pose.orientation.w = 0.0
                    cur_waypoint.pose.orientation.z = 0.0

                    waypoints_marker.markers.append(cur_waypoint)

                id = 0
                for m in waypoints_marker.markers:
                    m.id = id
                    id += 1

                self.waypoints_pub.publish(waypoints_marker)
                # print("published waypoints")

                if current_distance_dif < 0.6:
                    self.waypoints.pop(0)

                self.goal.pose.position.x = self.waypoints[0][0]
                self.goal.pose.position.y = self.waypoints[0][1]

                self.subgoals_pub.publish(self.goal)

            elif distance_to_goal <= 1.0:
                self.result_val = True
                self.result_pub.publish(Bool(data=self.result_val))


def main(args=None):
    rclpy.init(args=args)
    navistar_nav_stack_client = NaviSTARNavStackClient()

    try:
        rclpy.spin(navistar_nav_stack_client)
    except KeyboardInterrupt:
        navistar_nav_stack_client.on_shutdown()
        navistar_nav_stack_client.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
