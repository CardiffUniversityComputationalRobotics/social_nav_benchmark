#include <chrono>
#include <functional>
#include <memory>
#include <string>

#include "rclcpp/rclcpp.hpp"
#include <geometry_msgs/msg/pose_stamped.hpp>
#include <std_msgs/msg/bool.hpp>

using namespace std::chrono_literals;

/* This example creates a subclass of Node and uses std::bind() to register a
* member function as a callback from the timer. */

class PublisherPose : public rclcpp::Node
{
  public:
    PublisherPose()
    : Node("pose_publisher"), count_(0)
    {
      publisher_ = this->create_publisher<geometry_msgs::msg::PoseStamped>("/goal_pose", 10);
      publisher2_ = this->create_publisher<std_msgs::msg::Bool>("/goal_available", 10);
      timer_ = this->create_wall_timer(
      500ms, std::bind(&PublisherPose::timer_callback, this));
    }

  private:
    void timer_callback()
    {
        // double x_goal = -9.2;
        // double y_goal = -16.6;
        double x_goal = -9.0;
        double y_goal = -2.0;
        
        geometry_msgs::msg::PoseStamped pose_goal_msg;
        pose_goal_msg.header.frame_id = "map";

        pose_goal_msg.pose.position.x = float(x_goal);
        pose_goal_msg.pose.position.y = float(y_goal);
        pose_goal_msg.pose.position.z = 0.0;

        pose_goal_msg.pose.orientation.x = 0.0;
        pose_goal_msg.pose.orientation.y = 0.0;
        pose_goal_msg.pose.orientation.z = 0.0;
        pose_goal_msg.pose.orientation.w = 0.0;
        publisher_->publish(pose_goal_msg);

        std_msgs::msg::Bool answ_;
        answ_.data = true;
        publisher2_->publish(answ_);
    }
    rclcpp::TimerBase::SharedPtr timer_;
    rclcpp::Publisher<geometry_msgs::msg::PoseStamped>::SharedPtr publisher_;
    rclcpp::Publisher<std_msgs::msg::Bool>::SharedPtr publisher2_;
    size_t count_;
};

int main(int argc, char * argv[])
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<PublisherPose>());
  rclcpp::shutdown();
  return 0;
}