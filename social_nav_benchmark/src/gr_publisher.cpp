#include <chrono>
#include <functional>
#include <memory>
#include <string>

#include "rclcpp/rclcpp.hpp"
#include <sas_msgs/msg/social_affordance_space.hpp>
#include <std_msgs/msg/bool.hpp>

using namespace std::chrono_literals;

/* This example creates a subclass of Node and uses std::bind() to register a
* member function as a callback from the timer. */

class PublisherGR : public rclcpp::Node
{
  public:
    PublisherGR()
    : Node("publisher_gr"), count_(0)
    {
      publisher_ = this->create_publisher<sas_msgs::msg::SocialAffordanceSpace>("/goal_region", 10);
      publisher2_ = create_publisher<std_msgs::msg::Bool>("/goal_available", 10);
      timer_ = this->create_wall_timer(
      500ms, std::bind(&PublisherGR::timer_callback, this));
    }

  private:
    void timer_callback()
    {
        double x_goal = -9.5;
        double y_goal = 0.0;
        double yaw_goal = -1.57;
        double goal_width_ = 2.4;
        double goal_height_ = 2.0;

        sas_msgs::msg::SocialAffordanceSpace gr_goal_msg;
        gr_goal_msg.header.frame_id = "map";
        gr_goal_msg.pose.x = x_goal;
        gr_goal_msg.pose.y = y_goal;
        gr_goal_msg.pose.theta = yaw_goal;

        geometry_msgs::msg::Point pointA_, pointB_, pointC_, pointD_ ;
        gr_goal_msg.vertices.clear();

        pointA_.x = x_goal + (goal_width_/2)*std::sin(yaw_goal);
        pointA_.y = y_goal - (goal_width_/2)*std::cos(yaw_goal);
        pointA_.z = 0.0;
        gr_goal_msg.vertices.push_back(pointA_);

        pointB_.x = x_goal - (goal_width_/2)*std::sin(yaw_goal);
        pointB_.y = y_goal + (goal_width_/2)*std::cos(yaw_goal);
        pointB_.z = 0.0;
        gr_goal_msg.vertices.push_back(pointB_);

        double goal_width_2_ = (goal_width_*4)/goal_height_;

        pointD_.x = (x_goal + goal_height_*std::cos(yaw_goal)) - (goal_width_2_/2)*std::sin(yaw_goal);
        pointD_.y = (y_goal + goal_height_*std::sin(yaw_goal)) + (goal_width_2_/2)*std::cos(yaw_goal);
        pointD_.z = 0.0;
        gr_goal_msg.vertices.push_back(pointD_);

        pointC_.x = (x_goal + goal_height_*std::cos(yaw_goal)) + (goal_width_2_/2)*std::sin(yaw_goal);
        pointC_.y = (y_goal + goal_height_*std::sin(yaw_goal)) - (goal_width_2_/2)*std::cos(yaw_goal);
        pointC_.z = 0.0;
        gr_goal_msg.vertices.push_back(pointC_);

        publisher_->publish(gr_goal_msg);

        std_msgs::msg::Bool answ_;
        answ_.data = true;
        publisher2_->publish(answ_);
    }

    rclcpp::TimerBase::SharedPtr timer_;
    rclcpp::Publisher<sas_msgs::msg::SocialAffordanceSpace>::SharedPtr publisher_;
    rclcpp::Publisher<std_msgs::msg::Bool>::SharedPtr publisher2_;
    size_t count_;
};

int main(int argc, char * argv[])
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<PublisherGR>());
  rclcpp::shutdown();
  return 0;
}