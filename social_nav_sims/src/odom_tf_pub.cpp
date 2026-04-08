#include "rclcpp/rclcpp.hpp"
#include "tf2_ros/transform_broadcaster.h"
#include "nav_msgs/msg/odometry.hpp"
#include "geometry_msgs/msg/transform_stamped.hpp"
#include "tf2/LinearMath/Quaternion.h"

class OdomTFPub : public rclcpp::Node
{

    rclcpp::Subscription<nav_msgs::msg::Odometry>::SharedPtr subscription_;
    std::unique_ptr<tf2_ros::TransformBroadcaster> tf_broadcaster_;
    std::string odom_topic_, parent_frame_, child_frame_;

public:
    OdomTFPub()
        : Node("odom_tf_publisher")
    {

        // loading parameters
        odom_topic_ = this->declare_parameter<std::string>("odom_topic", "odom");
        parent_frame_ = this->declare_parameter<std::string>("parent_frame");
        child_frame_ = this->declare_parameter<std::string>("child_frame");

        // Initialize the transform broadcaster
        tf_broadcaster_ =
            std::make_unique<tf2_ros::TransformBroadcaster>(*this);

        subscription_ = this->create_subscription<nav_msgs::msg::Odometry>(
            odom_topic_, 10,
            std::bind(&OdomTFPub::odom_cb, this, std::placeholders::_1));
    }

private:
    void odom_cb(const std::shared_ptr<nav_msgs::msg::Odometry> odom_data)
    {
        geometry_msgs::msg::TransformStamped t;

        t.header.stamp = this->get_clock()->now();
        t.header.frame_id = parent_frame_;
        t.child_frame_id = child_frame_;

        t.transform.translation.x = odom_data->pose.pose.position.x;
        t.transform.translation.y = odom_data->pose.pose.position.y;
        t.transform.translation.z = 0.0;

        t.transform.rotation.x = odom_data->pose.pose.orientation.x;
        t.transform.rotation.y = odom_data->pose.pose.orientation.y;
        t.transform.rotation.z = odom_data->pose.pose.orientation.z;
        t.transform.rotation.w = odom_data->pose.pose.orientation.w;

        // Send the transformation
        tf_broadcaster_->sendTransform(t);
    }
};

int main(int argc, char *argv[])
{
    rclcpp::init(argc, argv);
    rclcpp::spin(std::make_shared<OdomTFPub>());
    rclcpp::shutdown();
    return 0;
}
