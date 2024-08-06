import rclpy
import time
from rclpy.node import Node
from rclpy.action import ActionClient
from sfm_diff_drive.action import SFMDrive
from nav2_msgs.action import NavigateToPose
from std_msgs.msg import Bool
from sensor_msgs.msg import PointCloud2


class SFMDriveClient(Node):

    def __init__(self):
        super().__init__("sfm_drive_client")

        self.sfm_client = ActionClient(self, SFMDrive, "sfm_drive_node")
        self.dwb_client = ActionClient(self, NavigateToPose, "navigate_to_pose")
        self.goal_av_pub = self.create_publisher(Bool, "/goal_available", 10)

        self.declare_parameter("x_goal", "0")
        self.declare_parameter("y_goal", "0")

    def send_goals(self):
        time.sleep(10)  # Sleep for 10 seconds to wait for other nodes to initialize

        x_goal = self.get_parameter("x_goal").get_parameter_value().string_value
        y_goal = self.get_parameter("y_goal").get_parameter_value().string_value

        self.sfm_client.wait_for_server()
        self.dwb_client.wait_for_server()

        dwb_goal = NavigateToPose.Goal()
        dwb_goal.pose.header.frame_id = "map"
        dwb_goal.pose.header.stamp = self.get_clock().now().to_msg()
        dwb_goal.pose.pose.position.x = float(x_goal)
        dwb_goal.pose.pose.position.y = float(y_goal)
        dwb_goal.pose.pose.orientation.w = 1.0

        self.dwb_client.send_goal(dwb_goal)
        time.sleep(3)

        sfm_goal = SFMDrive.Goal()
        sfm_goal.goal.x = float(x_goal)
        sfm_goal.goal.y = float(y_goal)

        self.sfm_client.send_goal(sfm_goal)
        self.goal_av_pub.publish(Bool(data=True))

        while True:
            self.dwb_client.send_goal(dwb_goal)
            time.sleep(0.5)

        result = self.sfm_client.wait_for_result()
        return result

    def main(self):
        self.get_logger().info("Waiting for PointCloud2 message...")
        self.create_subscription(
            PointCloud2, "/camera/depth/color/points", self.pointcloud_callback, 10
        )

    def pointcloud_callback(self, msg):
        self.get_logger().info(
            "Received PointCloud2 message, starting to send goals..."
        )
        result = self.send_goals()
        self.get_logger().info(f"Result: {result}")
        self.destroy_node()


def main(args=None):
    rclpy.init(args=args)
    sfm_drive_client = SFMDriveClient()

    try:
        sfm_drive_client.main()
        rclpy.spin(sfm_drive_client)
    except KeyboardInterrupt:
        pass
    finally:
        rclpy.shutdown()


if __name__ == "__main__":
    main()
