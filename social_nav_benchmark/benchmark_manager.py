"""Python benchmark manager node for automated navigation runs."""

import csv
import itertools
import math
import os
import random
import time

from geometry_msgs.msg import PoseStamped, Twist, TwistStamped
from nav_msgs.msg import Odometry
import rclpy
from rclpy.node import Node
from ros_gz_interfaces.msg import Entity
from ros_gz_interfaces.srv import SetEntityPose
from std_msgs.msg import Bool
import yaml

# Conditions and checked outcome of every run, one row per run in the run log
RUN_LOG_FIELDS = [
    "run_id",
    "seed",
    "approach",
    "scenario",
    "start_index",
    "goal_index",
    "start_x",
    "start_y",
    "goal_x",
    "goal_y",
    "reported_success",
    "outcome",
    "final_distance_to_goal",
    "erase_map_subscribers",
    "sim_duration",
    "wall_duration",
    "wall_reset_overhead",
]


def make_schedule(n_positions, seed):
    """Return every ordered (start, goal) pair once, in a seeded order."""
    pairs = list(itertools.permutations(range(n_positions), 2))
    random.Random(seed).shuffle(pairs)
    return pairs


class CmdVelPublisher:
    """publish(Twist) sends TwistStamped, except on Humble where it sends plain Twist.

    Jazzy's ros_gz bridges, ros2_control and Nav2 expect stamped velocity commands.
    """

    def __init__(self, node, topic, qos):
        self._node = node
        self._stamped = os.environ.get("ROS_DISTRO") != "humble"
        msg_type = TwistStamped if self._stamped else Twist
        self._pub = node.create_publisher(msg_type, topic, qos)

    def publish(self, twist):
        if self._stamped:
            msg = TwistStamped()
            msg.header.stamp = self._node.get_clock().now().to_msg()
            msg.twist = twist
            twist = msg
        self._pub.publish(twist)


class Benchmark(Node):
    """Run repeated benchmark trials and coordinate resets between runs."""

    def __init__(self):
        """Initialise the benchmark manager node."""
        super().__init__("benchmark_manager_node")

        self.seconds_to_run_ = float(
            self.declare_parameter("max_run_time", 600.0).value
        )
        self.max_n_runs_ = int(self.declare_parameter("max_n_runs", 150).value)
        self.robot_ = str(self.declare_parameter("robot", "stretch").value)
        self.scenario_pose_file_ = str(
            self.declare_parameter("scenario_pose_file", "").value
        )
        self.goal_reached_topic_ = str(
            self.declare_parameter("goal_reached_topic", "/goal_reached").value
        )
        self.stop_motion_topic_ = str(
            self.declare_parameter("stop_motion_topic", "/stop_motion").value
        )
        self.erase_map_topic_ = str(
            self.declare_parameter(
                "erase_map_topic",
                "/smf_move_base_mapper/erase_map",
            ).value
        )
        self.goal_publish_delay_ = float(
            self.declare_parameter("goal_publish_delay", 10.0).value
        )
        self.reset_retry_period_ = float(
            self.declare_parameter("reset_retry_period", 5.0).value
        )
        self.respawn_delay_after_goal_ = float(
            self.declare_parameter("respawn_delay_after_goal", 0.5).value
        )
        self.erase_map_delay_after_respawn_ = float(
            self.declare_parameter(
                "erase_map_delay_after_respawn",
                0.5,
            ).value
        )
        self.respawn_service_name_ = str(
            self.declare_parameter(
                "respawn_service_name",
                "/respawn_robot",
            ).value
        )
        self.respawn_request_timeout_ = float(
            self.declare_parameter("respawn_request_timeout", 2.0).value
        )
        # Same queries for every approach: the seed fixes the order of the
        # start/goal pairs and is also passed to the crowd simulator
        self.seed_ = int(self.declare_parameter("seed", 0).value)
        # first_run:=k max_n_runs:=1 runs the query of run k again
        self.first_run_ = int(self.declare_parameter("first_run", 1).value)
        self.run_log_file_ = os.path.expanduser(
            str(self.declare_parameter("run_log_file", "").value)
        )
        self.approach_ = str(self.declare_parameter("approach", "").value)
        self.scenario_ = str(self.declare_parameter("scenario", "").value)
        # Success check independent of the approach: a reported success only
        # counts if the ground-truth position of the robot is near the goal
        self.goal_tolerance_ = float(
            self.declare_parameter("goal_tolerance", 0.5).value
        )
        self.odom_topic_ = str(
            self.declare_parameter("odom_topic", "/odom_groundtruth").value
        )
        self.positions_ = self._load_scenario_positions()
        self.schedule_ = make_schedule(len(self.positions_), self.seed_)

        self.goal_has_reached_ = False
        self.goal_sent_ = False
        self.reset_pending_ = True
        self.timer_count_ = 0.0
        self.n_run_ = 0
        self.goal_publish_time_ = 0.0
        self.next_reset_attempt_time_ = 0.0
        self.map_erase_pending_ = False
        self.map_erase_time_ = 0.0
        self.waiting_for_respawn_service_ = False
        self.respawn_future_ = None
        self.respawn_request_time_ = 0.0
        self.timer_start_ = 0.0
        self.current_start_x_ = 0.0
        self.current_start_y_ = 0.0
        self.current_goal_x_ = 0.0
        self.current_goal_y_ = 0.0
        self.start_index_ = 0
        self.goal_index_ = 0
        self.robot_xy_ = None
        self.outcomes_ = {"success": 0, "false_report": 0, "timeout": 0}
        self.warned_no_eraser_ = False
        self.finished_ = False
        self.wall_goal_time_ = time.monotonic()
        self.wall_last_finish_ = None

        self.pose_goal_pub_ = self.create_publisher(
            PoseStamped,
            "/goal_pose",
            10,
        )
        self.cmd_vel_pub_ = CmdVelPublisher(self, "cmd_vel", 10)
        self.goal_available_pub_ = self.create_publisher(
            Bool,
            "/goal_available",
            10,
        )
        self.save_metrics_pub_ = self.create_publisher(
            Bool,
            "/save_metrics",
            10,
        )
        self.stop_motion_pub_ = self.create_publisher(
            Bool,
            self.stop_motion_topic_,
            10,
        )
        self.erase_map_pub_ = self.create_publisher(
            Bool,
            self.erase_map_topic_,
            10,
        )
        self.pose_goal_msg_ = PoseStamped()
        self.respawn_client_ = self.create_client(
            SetEntityPose,
            self.respawn_service_name_,
        )

        self.goal_reached_sub_ = self.create_subscription(
            Bool,
            self.goal_reached_topic_,
            self.goal_reached_callback,
            10,
        )
        self.odom_sub_ = self.create_subscription(
            Odometry,
            self.odom_topic_,
            self.odom_callback,
            10,
        )

        self.timer_ = self.create_timer(0.1, self.timer_callback)

    def timer_callback(self):
        """Advance the benchmark state machine."""
        if self.finished_:
            return
        current_time = self.get_clock().now().nanoseconds / 1e9

        if self.reset_pending_:
            self.publish_goal_available(False)
            if self.map_erase_pending_:
                if current_time >= self.map_erase_time_:
                    self._finish_successful_reset(current_time)
                    self.reset_pending_ = False
                    self.map_erase_pending_ = False
                    self.waiting_for_respawn_service_ = False
                    self.get_logger().info(
                        "Map erase requested. Benchmark manager is "
                        "waiting to publish the next goal."
                    )
                return

            if self.respawn_future_ is not None:
                if self._handle_respawn_response(current_time):
                    self.map_erase_pending_ = True
                    self.map_erase_time_ = (
                        current_time + self.erase_map_delay_after_respawn_
                    )
                    self.next_reset_attempt_time_ = 0.0
                    self.waiting_for_respawn_service_ = False
                    self.get_logger().info(
                        "Respawn service completed. Waiting "
                        f"{self.erase_map_delay_after_respawn_:.1f} seconds "
                        "before erasing the map."
                    )
                return

            if current_time < self.next_reset_attempt_time_:
                return

            if self._send_respawn_request(current_time):
                self.waiting_for_respawn_service_ = False
            else:
                self.next_reset_attempt_time_ = current_time + self.reset_retry_period_
                if not self.waiting_for_respawn_service_:
                    self.waiting_for_respawn_service_ = True
                    self.get_logger().info(
                        "Waiting for respawn service "
                        f"{self.respawn_service_name_} before relocating "
                        f"{self.robot_}."
                    )
            return

        if not self.goal_sent_:
            self.publish_goal_available(False)
            if current_time >= self.goal_publish_time_:
                self.publish_goal()
                self.goal_sent_ = True
                self.timer_start_ = current_time
            return

        self.timer_count_ = current_time - self.timer_start_

        if self.timer_count_ >= self.seconds_to_run_ or self.goal_has_reached_:
            self.finish_run(current_time)
        # else:
        #     self.publish_goal_available(True)

    def publish_goal_available(self, send_data):
        """Publish the goal-availability flag for the current run."""
        answer = Bool()
        answer.data = send_data
        self.goal_available_pub_.publish(answer)

    def publish_stop_motion(self, stop_motion):
        """Publish whether the navigation system should stop moving."""
        stop_motion_msg = Bool()
        stop_motion_msg.data = stop_motion
        self.stop_motion_pub_.publish(stop_motion_msg)

    def publish_erase_map(self):
        """Publish a request for the mapper to erase its current map."""
        if (
            self.erase_map_pub_.get_subscription_count() == 0
            and not self.warned_no_eraser_
        ):
            self.get_logger().warning(
                f"No subscriber on {self.erase_map_topic_}: the approach keeps its map "
                "between runs (the map erase is optional)"
            )
            self.warned_no_eraser_ = True
        erase_map_msg = Bool()
        erase_map_msg.data = True
        self.erase_map_pub_.publish(erase_map_msg)

    def publish_goal(self):
        """Publish the prepared goal pose after the reset delay."""
        self.publish_stop_motion(False)
        self.pose_goal_msg_.header.stamp = self.get_clock().now().to_msg()
        self.pose_goal_pub_.publish(self.pose_goal_msg_)
        self.publish_goal_available(True)
        self.wall_goal_time_ = time.monotonic()
        self.get_logger().info(
            f"Run {self.n_run_ + self.first_run_}: published goal "
            f"{self.goal_index_} ({self.current_goal_x_:.2f}, "
            f"{self.current_goal_y_:.2f}) from start {self.start_index_} "
            f"(seed {self.seed_})"
        )

    def _prepare_next_run(self):
        """Take the next start/goal pair of the balanced, seeded schedule."""
        self.start_index_, self.goal_index_ = self.schedule_[
            (self.n_run_ + self.first_run_ - 1) % len(self.schedule_)
        ]
        self.current_start_x_, self.current_start_y_ = self.positions_[
            self.start_index_
        ]
        self.current_goal_x_, self.current_goal_y_ = self.positions_[self.goal_index_]
        self.pose_goal_msg_.header.frame_id = "map"
        self.pose_goal_msg_.pose.position.x = self.current_goal_x_
        self.pose_goal_msg_.pose.position.y = self.current_goal_y_
        self.pose_goal_msg_.pose.position.z = 0.0
        self.pose_goal_msg_.pose.orientation.x = 0.0
        self.pose_goal_msg_.pose.orientation.y = 0.0
        self.pose_goal_msg_.pose.orientation.z = 0.0
        self.pose_goal_msg_.pose.orientation.w = 1.0

    def _send_respawn_request(self, current_time):
        """Send an asynchronous request to respawn the robot at a new pose."""
        if not self.respawn_client_.wait_for_service(timeout_sec=0.0):
            return False

        self._prepare_next_run()

        request = SetEntityPose.Request()
        request.entity.name = self.robot_
        request.entity.type = Entity.MODEL
        request.pose.position.x = self.current_start_x_
        request.pose.position.y = self.current_start_y_
        request.pose.position.z = 0.1
        request.pose.orientation.x = 0.0
        request.pose.orientation.y = 0.0
        request.pose.orientation.z = 1.0
        request.pose.orientation.w = 0.0

        self.respawn_future_ = self.respawn_client_.call_async(request)
        self.respawn_request_time_ = current_time
        self.get_logger().info(
            "Requested respawn for "
            f"{self.robot_} at "
            f"({self.current_start_x_:.2f}, {self.current_start_y_:.2f}) "
            f"through {self.respawn_service_name_}."
        )
        return True

    def _handle_respawn_response(self, current_time):
        """Process the pending respawn service response when it arrives."""
        if not self.respawn_future_.done():
            if (
                current_time - self.respawn_request_time_
                >= self.respawn_request_timeout_
            ):
                self.get_logger().warning(
                    "Timed out waiting for respawn service "
                    f"{self.respawn_service_name_}."
                )
                self.respawn_future_ = None
                self.next_reset_attempt_time_ = current_time + self.reset_retry_period_
            return False

        try:
            response = self.respawn_future_.result()
        except Exception as exc:  # pragma: no cover
            self.get_logger().warning(
                f"Respawn service request for {self.robot_} failed: {exc}"
            )
            self.respawn_future_ = None
            self.next_reset_attempt_time_ = current_time + self.reset_retry_period_
            return False

        self.respawn_future_ = None
        if not response.success:
            self.get_logger().warning(
                f"Respawn service {self.respawn_service_name_} rejected "
                f"the request for {self.robot_}."
            )
            self.next_reset_attempt_time_ = current_time + self.reset_retry_period_
            return False

        return True

    def _finish_successful_reset(self, current_time):
        """Erase the map and schedule the next goal after a respawn."""
        self.cmd_vel_pub_.publish(Twist())
        self.publish_erase_map()
        self.goal_has_reached_ = False
        self.goal_sent_ = False
        self.timer_count_ = 0.0
        self.next_reset_attempt_time_ = 0.0
        self.goal_publish_time_ = current_time + self.goal_publish_delay_
        self.publish_goal_available(False)
        self.get_logger().info(
            "Erase-map request sent after respawning robot at "
            f"({self.current_start_x_:.2f}, {self.current_start_y_:.2f}) "
            "and prepared next goal "
            f"({self.current_goal_x_:.2f}, {self.current_goal_y_:.2f})"
        )

    def goal_reached_callback(self, msg):
        """Mark a successful goal message as completing the run."""
        if not self.goal_sent_ or not msg.data:
            return

        self.goal_has_reached_ = True

    def odom_callback(self, msg):
        """Keep the latest ground-truth position of the robot."""
        self.robot_xy_ = (msg.pose.pose.position.x, msg.pose.pose.position.y)

    def _distance_to_goal(self):
        """Return the ground-truth distance to the goal, or NaN if unknown."""
        if self.robot_xy_ is None:
            return float("nan")
        return math.hypot(
            self.robot_xy_[0] - self.current_goal_x_,
            self.robot_xy_[1] - self.current_goal_y_,
        )

    def finish_run(self, current_time):
        """Save metrics, log the checked outcome and advance the benchmark."""
        self.publish_goal_available(False)
        self.publish_stop_motion(True)
        self.get_logger().warning("Resetting the navigation system")

        save_metrics_msg = Bool()
        save_metrics_msg.data = True
        self.save_metrics_pub_.publish(save_metrics_msg)

        distance = self._distance_to_goal()
        if self.robot_xy_ is None:
            self.get_logger().warning(
                f"No ground truth on {self.odom_topic_}: success cannot be checked"
            )
        if self.goal_has_reached_ and distance <= self.goal_tolerance_:
            outcome = "success"
        elif self.goal_has_reached_:
            outcome = "false_report"
        else:
            outcome = "timeout"
        self.outcomes_[outcome] += 1
        self.get_logger().info(
            f"Run {self.n_run_ + self.first_run_}: {outcome}, robot "
            f"{distance:.2f} m from the goal"
        )
        self._log_run(distance, outcome, current_time)

        self.n_run_ += 1
        if self.n_run_ >= self.max_n_runs_:
            self.finished_ = True
            self._log_benchmark_finished()
            # Give the recorder time to save the last row before everything stops
            self.create_timer(2.0, rclpy.shutdown)
            return

        self.publish_erase_map()
        self.reset_pending_ = True
        self.map_erase_pending_ = False
        self.next_reset_attempt_time_ = current_time + self.respawn_delay_after_goal_
        self.get_logger().info(
            "Erase-map request sent before relocation. Waiting "
            f"{self.respawn_delay_after_goal_:.1f} seconds before "
            "relocating the robot."
        )

    def _log_run(self, distance, outcome, current_time):
        """Append the conditions and outcome of the finished run to the run log."""
        now = time.monotonic()
        # Wall time from the end of the previous run to this goal, empty for the first run
        reset_overhead = (
            ""
            if self.wall_last_finish_ is None
            else round(self.wall_goal_time_ - self.wall_last_finish_, 3)
        )
        self.wall_last_finish_ = now
        if not self.run_log_file_:
            return
        row = {
            "run_id": self.n_run_ + self.first_run_,
            "seed": self.seed_,
            "approach": self.approach_,
            "scenario": self.scenario_,
            "start_index": self.start_index_,
            "goal_index": self.goal_index_,
            "start_x": self.current_start_x_,
            "start_y": self.current_start_y_,
            "goal_x": self.current_goal_x_,
            "goal_y": self.current_goal_y_,
            "reported_success": int(self.goal_has_reached_),
            "outcome": outcome,
            "final_distance_to_goal": round(distance, 3),
            "erase_map_subscribers": self.erase_map_pub_.get_subscription_count(),
            "sim_duration": round(current_time - self.timer_start_, 3),
            "wall_duration": round(now - self.wall_goal_time_, 3),
            "wall_reset_overhead": reset_overhead,
        }
        directory = os.path.dirname(self.run_log_file_)
        if directory:
            os.makedirs(directory, exist_ok=True)
        new_file = not os.path.exists(self.run_log_file_)
        with open(self.run_log_file_, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=RUN_LOG_FIELDS)
            if new_file:
                writer.writeheader()
            writer.writerow(row)

    def _load_scenario_positions(self):
        """Load benchmark poses from the selected scenario YAML file."""
        if not self.scenario_pose_file_:
            raise ValueError("scenario_pose_file parameter must be set.")

        with open(self.scenario_pose_file_, "r", encoding="utf-8") as stream:
            scenario_data = yaml.safe_load(stream) or {}

        positions = scenario_data.get("positions", [])
        if len(positions) < 2:
            raise ValueError("Scenario pose file must define at least two positions.")

        parsed_positions = []
        for index, position in enumerate(positions):
            if not isinstance(position, list) or len(position) < 2:
                raise ValueError(
                    "Each scenario position must be a two-value list. "
                    f"Invalid entry at index {index}: {position}"
                )
            parsed_positions.append((float(position[0]), float(position[1])))

        self.get_logger().info(
            f"Loaded {len(parsed_positions)} poses from " f"{self.scenario_pose_file_}"
        )
        return parsed_positions

    def _log_benchmark_finished(self):
        """Print how many runs succeeded, were falsely reported or timed out."""
        o = self.outcomes_
        self.get_logger().warning(
            f"Benchmark finished after {self.n_run_} runs. Successes: "
            f"{o['success']}, false reports (goal reported but robot more than "
            f"{self.goal_tolerance_} m away): {o['false_report']}, timeouts: "
            f"{o['timeout']}. Run log: {self.run_log_file_ or 'disabled'}"
        )


def main(args=None):
    """Run the benchmark manager node."""
    rclpy.init(args=args)
    node = Benchmark()

    try:
        rclpy.spin(node)
    finally:
        if rclpy.ok():
            rclpy.shutdown()
