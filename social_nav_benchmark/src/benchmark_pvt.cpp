#include <benchmark_pvt.hpp>

BenchmarkPvt::BenchmarkPvt(rclcpp::Node& node)
: node_(node)
{
  pose_goal_pub_ = node_.create_publisher<geometry_msgs::msg::PoseStamped>("/goal_pose", 10);
  visualizeGoalPosePub_ = node_.create_publisher<visualization_msgs::msg::Marker>("/goal_pose_visualise", 10);
  gr_goal_pub = node_.create_publisher<sas_msgs::msg::SocialAffordanceSpace>("/goal_region", 1);
  visualizeGoalRegionPub_ = node_.create_publisher<visualization_msgs::msg::Marker>("/goal_region_visualise", 10);
  cmd_vel_pub_ = node_.create_publisher<geometry_msgs::msg::Twist>("cmd_vel", 10);
  goal_available_pub_= node_.create_publisher<std_msgs::msg::Bool>("/goal_available", 10);

}

void BenchmarkPvt::PublishData(bool send_data)
{
  std_msgs::msg::Bool answ_;
  answ_.data = send_data;
  goal_available_pub_->publish(answ_);

  if (send_data)
  {
    gr_goal_pub->publish(gr_goal_msg);
    pose_goal_pub_->publish(pose_goal_msg);
    visualizeGoalRegionPub_->publish(visualizeGoalRegion_);
  }
}

void BenchmarkPvt::ResetSimulation()
{
  std::size_t i_1, i_2;
  static thread_local std::mt19937 rng{std::random_device{}()};
  std::uniform_int_distribution<std::size_t> dist(0, x_start_.size() - 1);

  i_1 = dist(rng);
  i_2 = i_1;

  while (i_1 == i_2)
  {
    i_2 = dist(rng);
  }

  this->GoalRegion(x_gr_goals_[i_2], y_gr_goals_[i_2], yaw_goals_[i_2]);
  this->GoalPose(x_goals_[i_2], y_goals_[i_2]);

  gz::msgs::Pose req;
  req.set_name(robot_);
  req.mutable_position()->set_x(x_start_[i_1]);
  req.mutable_position()->set_y(y_start_[i_1]);
  req.mutable_orientation()->set_x(0.0);
  req.mutable_orientation()->set_y(0.0);
  req.mutable_orientation()->set_z(1.0);
  req.mutable_orientation()->set_w(0.0);

  gz::msgs::Boolean res;
  bool result;
  unsigned int timeout = 1000; // Timeout in milliseconds

  bool executed = gz_node_.Request("/world/default/set_pose", req, timeout, res, result);

  if (executed && result && res.data())
  {
      RCLCPP_INFO(node_.get_logger(), "Successfully moved %s in Gazebo Sim", robot_.c_str());
  }
  else
  {
      RCLCPP_ERROR(node_.get_logger(), "Failed to move %s in Gazebo Sim", robot_.c_str());
  }

  geometry_msgs::msg::Twist msg;
  msg.linear.x = 0.0;
  msg.linear.y = 0.0;
  msg.linear.z = 0.0;
  msg.angular.x = 0.0;
  msg.angular.y = 0.0;
  msg.angular.z = 0.0;
  cmd_vel_pub_->publish(msg);

}

void BenchmarkPvt::GoalPose(double x_goal, double y_goal)
{ 
  pose_goal_msg.header.stamp = node_.now();
  pose_goal_msg.header.frame_id = "map";

  pose_goal_msg.pose.position.x = float(x_goal);
  pose_goal_msg.pose.position.y = float(y_goal);
  pose_goal_msg.pose.position.z = 0.0;

  pose_goal_msg.pose.orientation.x = 0.0;
  pose_goal_msg.pose.orientation.y = 0.0;
  pose_goal_msg.pose.orientation.z = 0.0;
  pose_goal_msg.pose.orientation.w = 1.0;
}

void BenchmarkPvt::GoalRegion(double x_goal, double y_goal, double yaw_goal)
{
  visualizeGoalRegion_.ns = "goal_region";
  visualizeGoalRegion_.id = 0;
  visualizeGoalRegion_.header.frame_id = "map";
  visualizeGoalRegion_.header.stamp = node_.now();
  visualizeGoalRegion_.type = visualization_msgs::msg::Marker::LINE_STRIP;
  visualizeGoalRegion_.action = visualization_msgs::msg::Marker::ADD;
  visualizeGoalRegion_.pose.orientation.w = 1.0;
  visualizeGoalRegion_.scale.x = 0.05;
  visualizeGoalRegion_.color.r = 0.0f;
  visualizeGoalRegion_.color.g = 1.0f;
  visualizeGoalRegion_.color.b = 0.0f;
  visualizeGoalRegion_.color.a = 1.0f;
  visualizeGoalRegion_.lifetime = rclcpp::Duration::from_seconds(0.0);


  gr_goal_msg.header.stamp = node_.now();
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
  visualizeGoalRegion_.points.push_back(pointA_);

  pointB_.x = x_goal - (goal_width_/2)*std::sin(yaw_goal);
  pointB_.y = y_goal + (goal_width_/2)*std::cos(yaw_goal);
  pointB_.z = 0.0;
  gr_goal_msg.vertices.push_back(pointB_);
  visualizeGoalRegion_.points.push_back(pointB_);

  double goal_width_2_ = (goal_width_*4)/goal_height_;

  pointD_.x = (x_goal + goal_height_*std::cos(yaw_goal)) - (goal_width_2_/2)*std::sin(yaw_goal);
  pointD_.y = (y_goal + goal_height_*std::sin(yaw_goal)) + (goal_width_2_/2)*std::cos(yaw_goal);
  pointD_.z = 0.0;
  gr_goal_msg.vertices.push_back(pointD_);
  visualizeGoalRegion_.points.push_back(pointD_);

  pointC_.x = (x_goal + goal_height_*std::cos(yaw_goal)) + (goal_width_2_/2)*std::sin(yaw_goal);
  pointC_.y = (y_goal + goal_height_*std::sin(yaw_goal)) - (goal_width_2_/2)*std::cos(yaw_goal);
  pointC_.z = 0.0;
  gr_goal_msg.vertices.push_back(pointC_);
  visualizeGoalRegion_.points.push_back(pointC_);
  visualizeGoalRegion_.points.push_back(pointA_);
}