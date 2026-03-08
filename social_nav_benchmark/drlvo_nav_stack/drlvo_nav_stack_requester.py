import rclpy
import time
from rclpy.node import Node
from std_msgs.msg import Bool
from geometry_msgs.msg import PoseStamped


class DRLVODriveClient(Node):

    def __init__(self):
        super().__init__("drlvo_drive_client")

        self.goal_av_pub = self.create_publisher(Bool, "/goal_available", 10)
        self.goal_dwb_pub = self.create_publisher(PoseStamped, "/goal_pose", 1)

        self.declare_parameter("x_goal", 0.0)
        self.declare_parameter("y_goal", 0.0)

    def send_goals(self):
        time.sleep(10)  # Sleep for 10 seconds to wait for other nodes to initialize

        x_goal = self.get_parameter("x_goal").get_parameter_value().double_value
        y_goal = self.get_parameter("y_goal").get_parameter_value().double_value

        dwb_goal = PoseStamped()
        dwb_goal.header.frame_id = "map"
        dwb_goal.header.stamp = self.get_clock().now().to_msg()
        dwb_goal.pose.position.x = float(x_goal)
        dwb_goal.pose.position.y = float(y_goal)
        dwb_goal.pose.orientation.w = 1.0

        self.goal_dwb_pub.publish(dwb_goal)

        self.goal_av_pub.publish(Bool(data=True))
        time.sleep(3)


def main(args=None):
    rclpy.init(args=args)
    drlvo_drive_client = DRLVODriveClient()

    time.sleep(20)

    rclpy.spin_once(
        drlvo_drive_client, timeout_sec=0.1
    )  # Ensure the subscription callback is processed at least once

    drlvo_drive_client.send_goals()

    try:
        rclpy.spin(drlvo_drive_client)
    except KeyboardInterrupt:
        pass
    finally:
        rclpy.shutdown()


if __name__ == "__main__":
    main()
