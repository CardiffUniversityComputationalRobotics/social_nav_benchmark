"""Python benchmark manager node for automated navigation runs."""

import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool

from social_nav_benchmark.benchmark_pvt import BenchmarkPvt


class Benchmark(Node):
    """Run repeated benchmark trials and coordinate resets between runs."""

    def __init__(self):
        """Initialise the benchmark manager node."""
        super().__init__("benchmark_manager_node")

        from social_nav_msgs.srv import SetReset

        self._set_reset_type = SetReset
        self.data_ptr_ = BenchmarkPvt(self)

        self.seconds_to_run_ = float(
            self.declare_parameter("max_run_time", 600.0).value
        )
        self.max_n_runs_ = int(self.declare_parameter("max_n_runs", 150).value)
        self.data_ptr_.nav_stack_ = str(
            self.declare_parameter("nav_stack", "sas").value
        )
        self.data_ptr_.robot_ = str(
            self.declare_parameter("robot", "stretch").value
        )
        self.data_ptr_.x_goals_ = list(
            self.declare_parameter("x_goals", [-9.6, -9.6]).value
        )
        self.data_ptr_.y_goals_ = list(
            self.declare_parameter("y_goals", [-17.39, -17.39]).value
        )
        self.data_ptr_.x_gr_goals_ = list(
            self.declare_parameter("x_gr_goals", [-9.6, -9.6]).value
        )
        self.data_ptr_.y_gr_goals_ = list(
            self.declare_parameter("y_gr_goals", [-17.39, -17.39]).value
        )
        self.data_ptr_.yaw_goals_ = list(
            self.declare_parameter("yaw_goals", [0.0, 0.0]).value
        )
        self.data_ptr_.goal_width_ = float(
            self.declare_parameter("goal_width", 2.4).value
        )
        self.data_ptr_.goal_height_ = float(
            self.declare_parameter("goal_height", 2.0).value
        )
        self.data_ptr_.x_start_ = list(
            self.declare_parameter("x_start", [-10.0, -10.0]).value
        )
        self.data_ptr_.y_start_ = list(
            self.declare_parameter("y_start", [-10.0, -10.0]).value
        )

        self.goal_has_reached_ = False
        self.goal_reached_check_ = False
        self.waiting_for_response = False
        self.timer_count_ = 0.0
        self.n_run_ = 0

        self.client_ = self.create_client(self._set_reset_type, "save_metrics")

        self.goal_reached_sub_ = self.create_subscription(
            Bool,
            "/goal_reached",
            self.reached_callback,
            10,
        )

        self.data_ptr_.reset_simulation()

        self.timer_ = self.create_timer(0.1, self.timer_callback)
        self.timer_start_ = self.get_clock().now().nanoseconds / 1e9

    def timer_callback(self):
        """Advance the benchmark state machine."""
        if self.waiting_for_response:
            self.data_ptr_.publish_data(False)
            return

        current_time = self.get_clock().now().nanoseconds / 1e9
        self.timer_count_ = current_time - self.timer_start_

        if self.timer_count_ >= self.seconds_to_run_ or self.goal_has_reached_:
            self.data_ptr_.publish_data(False)
            self.get_logger().warning("Reseting the Navigation system")

            if self.n_run_ > self.max_n_runs_:
                self._log_benchmark_finished()
                rclpy.shutdown()
                return

            if not self.client_.wait_for_service(timeout_sec=0.0):
                self.get_logger().warning(
                    "Waiting for 'save_metrics' service."
                )
                return

            request = self._set_reset_type.Request()
            request.data = True
            request.total_time = float(self.timer_count_)

            self.waiting_for_response = True
            self.goal_reached_check_ = True

            future = self.client_.async_send_request(request)
            future.add_done_callback(self.on_response)
        else:
            self.data_ptr_.publish_data(True)

    def on_response(self, future):
        """Handle the metrics service response and start the next run."""
        try:
            response = future.result()
        except Exception as exc:  # pragma: no cover - depends on ROS runtime
            self.get_logger().error(f"Failed to reset metrics state: {exc}")
            self.waiting_for_response = False
            return

        self.get_logger().info(response.message)

        self.data_ptr_.reset_simulation()

        self.waiting_for_response = False
        self.goal_has_reached_ = False
        self.timer_count_ = 0.0
        self.timer_start_ = self.get_clock().now().nanoseconds / 1e9
        self.n_run_ += 1

    def reached_callback(self, msg):
        """Store whether the current goal has been reached."""
        self.goal_has_reached_ = msg.data

    def _log_benchmark_finished(self):
        """Print the same completion banner as the C++ implementation."""
        self.get_logger().warning("------------------------------------------")
        self.get_logger().warning("--------Benchmark has finished------------")
        self.get_logger().warning("------------------------------------------")
        self.get_logger().warning(" ")
        self.get_logger().warning("All tests have successfully been completed")
        self.get_logger().warning(" ")
        self.get_logger().warning("------------------------------------------")
        self.get_logger().warning("------------------------------------------")


def main(args=None):
    """Run the benchmark manager node."""
    rclpy.init(args=args)
    node = Benchmark()

    try:
        rclpy.spin(node)
    finally:
        if rclpy.ok():
            rclpy.shutdown()
