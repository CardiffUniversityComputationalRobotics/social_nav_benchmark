#include <chrono>
#include <functional>
#include <memory>
#include <string>

#include "rclcpp/rclcpp.hpp"
#include <sas_msgs/msg/social_affordance_space.hpp>
#include <visualization_msgs/msg/marker.hpp>

using namespace std::chrono_literals;

/* This example creates a subclass of Node and uses std::bind() to register a
* member function as a callback from the timer. */

class VisualiseGR : public rclcpp::Node
{
  public:
    VisualiseGR()
    : Node("visualise_gr"), count_(0)
    {
      publisher_ = this->create_publisher<visualization_msgs::msg::Marker>("/goal_region_visualise", 10);
      timer_ = this->create_wall_timer(
      500ms, std::bind(&VisualiseGR::timer_callback, this));
    }

  private:
    void timer_callback()
    {
        double x_goal = -9.5;
        double y_goal = 0.0;
        double yaw_goal = -1.57;
        double goal_width_ = 2.4;
        double goal_height_ = 2.0;

        visualization_msgs::msg::Marker visualizeGoalRegion_;

        visualizeGoalRegion_.ns = "goal_region";
        visualizeGoalRegion_.id = 0;
        visualizeGoalRegion_.header.frame_id = "map";
        // visualizeGoalRegion_.header.stamp = node_.now();
        visualizeGoalRegion_.type = visualization_msgs::msg::Marker::LINE_STRIP;
        visualizeGoalRegion_.action = visualization_msgs::msg::Marker::ADD;
        visualizeGoalRegion_.pose.orientation.w = 1.0;
        visualizeGoalRegion_.scale.x = 0.05;
        visualizeGoalRegion_.color.r = 0.0f;
        visualizeGoalRegion_.color.g = 1.0f;
        visualizeGoalRegion_.color.b = 0.0f;
        visualizeGoalRegion_.color.a = 1.0f;
        visualizeGoalRegion_.lifetime = rclcpp::Duration::from_seconds(0.0);

        geometry_msgs::msg::Point pointA_, pointB_, pointC_, pointD_ ;

        pointA_.x = x_goal + (goal_width_/2)*std::sin(yaw_goal);
        pointA_.y = y_goal - (goal_width_/2)*std::cos(yaw_goal);
        pointA_.z = 0.0;
        visualizeGoalRegion_.points.push_back(pointA_);

        pointB_.x = x_goal - (goal_width_/2)*std::sin(yaw_goal);
        pointB_.y = y_goal + (goal_width_/2)*std::cos(yaw_goal);
        pointB_.z = 0.0;
        visualizeGoalRegion_.points.push_back(pointB_);

        double goal_width_2_ = (goal_width_*4)/goal_height_;

        pointD_.x = (x_goal + goal_height_*std::cos(yaw_goal)) - (goal_width_2_/2)*std::sin(yaw_goal);
        pointD_.y = (y_goal + goal_height_*std::sin(yaw_goal)) + (goal_width_2_/2)*std::cos(yaw_goal);
        pointD_.z = 0.0;
        visualizeGoalRegion_.points.push_back(pointD_);

        pointC_.x = (x_goal + goal_height_*std::cos(yaw_goal)) + (goal_width_2_/2)*std::sin(yaw_goal);
        pointC_.y = (y_goal + goal_height_*std::sin(yaw_goal)) - (goal_width_2_/2)*std::cos(yaw_goal);
        pointC_.z = 0.0;
        visualizeGoalRegion_.points.push_back(pointC_);
        visualizeGoalRegion_.points.push_back(pointA_);

        publisher_->publish(visualizeGoalRegion_);
    }

    rclcpp::TimerBase::SharedPtr timer_;
    rclcpp::Publisher<visualization_msgs::msg::Marker>::SharedPtr publisher_;
    size_t count_;
};

int main(int argc, char * argv[])
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<VisualiseGR>());
  rclcpp::shutdown();
  return 0;
}