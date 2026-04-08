#include "rclcpp/rclcpp.hpp"
#include <std_msgs/msg/bool.hpp>
#include <geometry_msgs/msg/twist.hpp>
#include "social_nav_msgs/srv/set_reset.hpp"

#include <benchmark_pvt.hpp>

#include <signal.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

#include <chrono>
#include <string>
#include <vector>
#include <random>

using namespace std::chrono_literals;

class Benchmark : public rclcpp::Node
{
  public:
    Benchmark();
    ~Benchmark() override;

  private:
    std::unique_ptr<BenchmarkPvt> dataPtr_;

    // ROS2 cycle
    void timer_callback();
    rclcpp::TimerBase::SharedPtr timer_;

    // ROS2 client
    rclcpp::Client<social_nav_msgs::srv::SetReset>::SharedPtr client_;
    void on_response(rclcpp::Client<social_nav_msgs::srv::SetReset>::SharedFuture future);

    // ROS2 subscribers
    void reachedCallback(const std_msgs::msg::Bool::SharedPtr msg_);
    rclcpp::Subscription<std_msgs::msg::Bool>::SharedPtr goal_reached_sub_;

    double timer_count_{0.0};
    double timer_start_{0.0};
    bool goal_has_reached_{false};
    bool goal_reached_check_{false};
    bool waiting_for_response{false};
    int max_n_runs_{100};
    int n_run_{0};
    double seconds_to_run_;
};