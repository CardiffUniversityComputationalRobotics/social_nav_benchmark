import rclpy
from rclpy.node import Node
import time
from sensor_msgs.msg import PointCloud2
from std_msgs.msg import Bool
from geometry_msgs.msg import PoseStamped


class KinoSmfNavStackClient(Node):
    def __init__(self):
        super().__init__("kino_smf_nav_stack_client_py")

        self.goal_av_pub = self.create_publisher(Bool, "/goal_available", 10)
        self.goal_controller = self.create_publisher(
            PoseStamped, "/kino_smf_move_base_planner/query_goal", 10
        )

        self.declare_parameter("x_goal", 0.0)
        self.declare_parameter("y_goal", 0.0)

    def send_goal(self):
        x_goal = self.get_parameter("x_goal").get_parameter_value().double_value
        y_goal = self.get_parameter("y_goal").get_parameter_value().double_value

        pose_msg = PoseStamped()
        pose_msg.pose.position.x = x_goal
        pose_msg.pose.position.y = y_goal
        pose_msg.pose.orientation.w = 1.0

        self.goal_controller.publish(pose_msg)
        self.goal_av_pub.publish(Bool(data=True))


def main(args=None):
    rclpy.init(args=args)

    node = KinoSmfNavStackClient()

    time.sleep(20)

    rclpy.spin_once(
        node, timeout_sec=0.1
    )  # Ensure the subscription callback is processed at least once

    node.send_goal()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass

    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
