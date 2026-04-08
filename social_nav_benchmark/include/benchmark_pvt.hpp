#include "rclcpp/rclcpp.hpp"
#include <std_msgs/msg/bool.hpp>
#include <geometry_msgs/msg/pose_stamped.hpp>
#include <geometry_msgs/msg/twist.hpp>
#include <sas_msgs/msg/social_affordance_space.hpp>
#include <visualization_msgs/msg/marker.hpp>


#include <gz/transport/Node.hh>
#include <gz/msgs/pose.pb.h>
#include <gz/msgs/boolean.pb.h>

#include <random>

using namespace std::chrono_literals;

class BenchmarkPvt {
public:
  explicit BenchmarkPvt(rclcpp::Node& node);
  
  void ResetSimulation();
  void PublishData(bool send_data);

  // Goal Stuff
  std::vector<double> x_goals_, y_goals_, x_start_, y_start_, yaw_goals_, x_gr_goals_, y_gr_goals_;
  double goal_width_, goal_height_;
  std::string nav_stack_, robot_;

private:
  void GoalPose(double x_goal, double y_goal);
  void GoalRegion(double x_goal, double y_goal, double yaw_goal);

  // GZ Sim stuff
  gz::transport::Node gz_node_;

  // ROS2 Stuff
  rclcpp::Node& node_;
  rclcpp::Publisher<geometry_msgs::msg::PoseStamped>::SharedPtr pose_goal_pub_;
  rclcpp::Publisher<visualization_msgs::msg::Marker>::SharedPtr visualizeGoalPosePub_;
  geometry_msgs::msg::PoseStamped pose_goal_msg;
  rclcpp::Publisher<sas_msgs::msg::SocialAffordanceSpace>::SharedPtr gr_goal_pub;
  rclcpp::Publisher<visualization_msgs::msg::Marker>::SharedPtr visualizeGoalRegionPub_;
  visualization_msgs::msg::Marker visualizeGoalRegion_;
  sas_msgs::msg::SocialAffordanceSpace gr_goal_msg;
  rclcpp::Publisher<std_msgs::msg::Bool>::SharedPtr goal_available_pub_;
  rclcpp::Publisher<geometry_msgs::msg::Twist>::SharedPtr cmd_vel_pub_;

};