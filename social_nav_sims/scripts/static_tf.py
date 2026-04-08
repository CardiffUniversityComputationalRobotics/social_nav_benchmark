#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import TransformStamped
import tf2_ros


class StaticTFPub(Node):
    def __init__(self):
        super().__init__("static_transform_publisher")

        # Obtener los parámetros del archivo de lanzamiento
        self.declare_parameter("parent_frame", "map")
        self.declare_parameter("child_frame", "odom")
        self.declare_parameter("x", 0.0)
        self.declare_parameter("y", 0.0)
        self.declare_parameter("z", 0.0)
        self.declare_parameter("qx", 0.0)
        self.declare_parameter("qy", 0.0)
        self.declare_parameter("qz", 0.0)
        self.declare_parameter("qw", 1.0)

        parent_frame = (
            self.get_parameter("parent_frame").get_parameter_value().string_value
        )
        child_frame = (
            self.get_parameter("child_frame").get_parameter_value().string_value
        )
        x = self.get_parameter("x").get_parameter_value().double_value
        y = self.get_parameter("y").get_parameter_value().double_value
        z = self.get_parameter("z").get_parameter_value().double_value
        qx = self.get_parameter("qx").get_parameter_value().double_value
        qy = self.get_parameter("qy").get_parameter_value().double_value
        qz = self.get_parameter("qz").get_parameter_value().double_value
        qw = self.get_parameter("qw").get_parameter_value().double_value

        self.broadcast_static_transform(
            parent_frame, child_frame, x, y, z, qx, qy, qz, qw
        )

    def broadcast_static_transform(
        self, parent_frame, child_frame, x, y, z, qx, qy, qz, qw
    ):
        broadcaster = tf2_ros.StaticTransformBroadcaster(self)
        static_transform_stamped = TransformStamped()

        static_transform_stamped.header.stamp = self.get_clock().now().to_msg()
        static_transform_stamped.header.frame_id = parent_frame
        static_transform_stamped.child_frame_id = child_frame

        static_transform_stamped.transform.translation.x = x
        static_transform_stamped.transform.translation.y = y
        static_transform_stamped.transform.translation.z = z
        static_transform_stamped.transform.rotation.x = qx
        static_transform_stamped.transform.rotation.y = qy
        static_transform_stamped.transform.rotation.z = qz
        static_transform_stamped.transform.rotation.w = qw

        broadcaster.sendTransform(static_transform_stamped)


def main(args=None):
    rclpy.init(args=args)
    node = StaticTFPub()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
