#include <benchmark_manager.hpp>

Benchmark::Benchmark() : Node("benchmark_manager_node"),
    dataPtr_(std::make_unique<BenchmarkPvt>(*this))
{
  seconds_to_run_ = declare_parameter<double>("max_run_time", 600.0);
  max_n_runs_ = declare_parameter<int>("max_n_runs", 150);
  dataPtr_->nav_stack_ = declare_parameter<std::string>("nav_stack", "sas");
  dataPtr_->robot_ = declare_parameter<std::string>("robot", "stretch");
  dataPtr_->x_goals_ = declare_parameter<std::vector<double>>("x_goals", {-9.6, -9.6});
  dataPtr_->y_goals_ = declare_parameter<std::vector<double>>("y_goals", {-17.39, -17.39});
  dataPtr_->x_gr_goals_ = declare_parameter<std::vector<double>>("x_gr_goals", {-9.6, -9.6});
  dataPtr_->y_gr_goals_ = declare_parameter<std::vector<double>>("y_gr_goals", {-17.39, -17.39});
  dataPtr_->yaw_goals_ = declare_parameter<std::vector<double>>("yaw_goals", {0.0, 0.0});
  dataPtr_->goal_width_ = declare_parameter<double>("goal_width", 2.4);
  dataPtr_->goal_height_ = declare_parameter<double>("goal_height", 2.0);
  dataPtr_->x_start_ = declare_parameter<std::vector<double>>("x_start", {-10.0, -10.0});
  dataPtr_->y_start_ = declare_parameter<std::vector<double>>("y_start", {-10.0, -10.0});


  n_run_ = 0;

  client_ = this->create_client<social_nav_msgs::srv::SetReset>("save_metrics");
  
  goal_reached_sub_ = this->create_subscription<std_msgs::msg::Bool>(
    "/goal_reached", 10,
    std::bind(&Benchmark::reachedCallback, this, std::placeholders::_1));

  dataPtr_->ResetSimulation();

  timer_ = create_wall_timer(100ms, std::bind(&Benchmark::timer_callback, this));

  rclcpp::Time t = this->now();
  timer_start_ = t.seconds();
}

Benchmark::~Benchmark()
{
  rclcpp::shutdown();
}


void Benchmark::timer_callback()
{

  if (waiting_for_response) {
    dataPtr_->PublishData(false);
    return;
  }
  // if(!waiting_for_response && goal_reached_check_)
  // {
  //   goal_reached_check_ = false;
  //   dataPtr_->PublishData(true);
  //   return;
  // }

  // dataPtr_->PublishData(true);

  rclcpp::Time t = this->now();
  timer_count_ = t.seconds() - timer_start_;

  // RCLCPP_INFO(get_logger(), "This is the time for the run: %f", timer_count_ );

  if (timer_count_ >= seconds_to_run_ || goal_has_reached_)
  {
    dataPtr_->PublishData(false);
    // Send a reset message
    RCLCPP_WARN(get_logger(), "Reseting the Navigation system");
    auto request = std::make_shared<social_nav_msgs::srv::SetReset::Request>();
    request->data = true;
    request->total_time = timer_count_;

    if (n_run_ > max_n_runs_)
    {
      RCLCPP_WARN(get_logger(), "------------------------------------------");
      RCLCPP_WARN(get_logger(), "--------Benchmark has finished------------");
      RCLCPP_WARN(get_logger(), "------------------------------------------");
      RCLCPP_WARN(get_logger(), " ");
      RCLCPP_WARN(get_logger(), "All tests have successfully been completed");
      RCLCPP_WARN(get_logger(), " ");
      RCLCPP_WARN(get_logger(), "------------------------------------------");
      RCLCPP_WARN(get_logger(), "------------------------------------------");
      rclcpp::shutdown();
    }
    
    waiting_for_response = true;
    goal_reached_check_ = true;
    
    (void)client_->async_send_request(request,
      std::bind(&Benchmark::on_response, this, std::placeholders::_1)
    );
  }
  else{
    dataPtr_->PublishData(true);
  }
}

void Benchmark::on_response(rclcpp::Client<social_nav_msgs::srv::SetReset>::SharedFuture future)
{
  const auto response = future.get();

  RCLCPP_INFO(this->get_logger(), response->message.c_str());

  dataPtr_->ResetSimulation();

  waiting_for_response = false;
  goal_has_reached_ = false;
  timer_count_ = 0.0;
  rclcpp::Time t = this->now();
  timer_start_ = t.seconds();
  n_run_++;
}

void Benchmark::reachedCallback(const std_msgs::msg::Bool::SharedPtr msg_)
{
  goal_has_reached_ = msg_->data;
}



int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<Benchmark>());
  rclcpp::shutdown();
  return 0;
}
