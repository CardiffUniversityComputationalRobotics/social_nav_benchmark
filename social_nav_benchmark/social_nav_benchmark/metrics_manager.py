#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from pathlib import Path
import os 
from datetime import date

# ROS2 msgs
from std_msgs.msg import Float32, Int32, Bool
from nav_msgs.msg import Odometry
from pedsim_msgs.msg import AgentStates
from sas_msgs.msg import Groups
from social_nav_msgs.srv import SetReset
from metrics_pvt import Metrics

# ROS2 stuff
from ament_index_python.packages import get_package_share_directory
class MetricsManager(Node):
    def __init__(self):
        super().__init__("metrics_manager_node")

        self.hz_ = 1/10
        self.goal_reached_ = 0
        self.goal_collision = 0
        self.goal_occlusion = 0
        self.goal_occluding = 0
        self.current_cpu_ = 0.0
        self.agent_states_ = None
        self.group_states_ = None
        self.robot_position_ = None
        self.goal_available_= False
        self.collision_counter_ = 0
        self.current_num_nodes_ = 0.0
        self.robot_velocities_ = None
        self.past_robot_position_ = None
        self.past_robot_velocities_ = None

        self.record_metrics = Metrics()

        # Parameter declaration
        self.declare_parameter("nav_stack", "psmm")
        self.nav_stack_ = self.get_parameter("nav_stack").value
        self.declare_parameter("measure_rate", 5.0)
        self.measure_rate_ = (
            self.get_parameter("measure_rate").get_parameter_value().double_value
        )
        self.declare_parameter("cpu_topic", "/cpu_monitor/planner/cpu")
        self.cpu_topic_ = (
            self.get_parameter("cpu_topic").get_parameter_value().string_value
        )
        self.declare_parameter("odom_topic", "/odom")
        self.odom_topic_ = (
            self.get_parameter("odom_topic").get_parameter_value().string_value
        )
        self.declare_parameter("num_nodes_topic", "/num_nodes")
        self.num_nodes_topic_ = (
            self.get_parameter("num_nodes_topic").get_parameter_value().string_value
        )
        self.declare_parameter("group_states_topic", "/relevant_groups")
        self.group_states_topic_ = (
            self.get_parameter("group_states_topic").get_parameter_value().string_value
        )
        self.declare_parameter("goal_reached_topic", "/goal_reached")
        self.goal_reached_topic_ = (
            self.get_parameter("goal_reached_topic").get_parameter_value().string_value
        )
        self.declare_parameter("goal_in_collision_topic", "robot_collision")
        self.goal_in_collision_topic_ = (
            self.get_parameter("goal_in_collision_topic").get_parameter_value().string_value
        )
        self.declare_parameter("goal_in_occlusion_topic", "robot_occluded")
        self.goal_in_occlusion_topic_ = (
            self.get_parameter("goal_in_occlusion_topic").get_parameter_value().string_value
        )
        self.declare_parameter("goal_is_occluding_topic", "robot_occluding")
        self.goal_is_occluding_topic_ = (
            self.get_parameter("goal_is_occluding_topic").get_parameter_value().string_value
        )
        self.declare_parameter("agent_states_topic", "/pedsim_simulator/simulated_agents")
        self.agent_states_topic_ = (
            self.get_parameter("agent_states_topic").get_parameter_value().string_value
        )
        self.declare_parameter("goal_available_topic", "/goal_available")
        self.goal_available_topic_ = (
            self.get_parameter("goal_available_topic").get_parameter_value().string_value
        )
        self.declare_parameter("collision_counter_topic", "/collision_counter")
        self.collision_counter_topic_ = (
            self.get_parameter("collision_counter_topic").get_parameter_value().string_value
        )

        self.hz_ = float(1/int(self.measure_rate_))
        self.record_metrics.hz_pvt_ = self.hz_ 

        # Create a new file to save data:
        self.path = os.path.join(get_package_share_directory('social_nav_benchmark'), 
                                 "results", "test_data.csv")
        ii_ = 1
        today_str = date.today().strftime("%d-%m-%Y")
        while os.path.exists(self.path):
            name_ = [today_str, "__", ii_, ".csv"]
            str_name_ = "".join(str(x) for x in name_)
            dir_ = [self.nav_stack_, "_planner"]
            str_dir_ = "".join(str(x) for x in dir_)
            relative_path_ = Path(get_package_share_directory('social_nav_benchmark'))
            relative_path_ = relative_path_.parents[2] 
            self.path = os.path.join(relative_path_, "src", "social_nav_benchmark",
                                 "results", str_dir_, str_name_)
            ii_ += 1

        # ROS2 subscribers
        self.create_subscription(Float32, self.cpu_topic_, self.cpu_callback, 10)
        self.create_subscription(Int32, self.num_nodes_topic_, self.num_nodes_callback, 10)
        self.create_subscription(Bool, self.goal_available_topic_, self.goal_callback, 10)
        self.create_subscription(Bool, self.goal_reached_topic_, self.goal_reached_callback, 10)
        self.create_subscription(Bool, self.goal_in_collision_topic_, self.goal_in_collision_callback, 10)
        self.create_subscription(Bool, self.goal_in_occlusion_topic_, self.goal_in_occlusion_callback, 10)
        self.create_subscription(Bool, self.goal_is_occluding_topic_, self.goal_is_occluding_callback, 10)
        self.create_subscription(AgentStates, self.agent_states_topic_, self.agents_callback, 10)
        self.create_subscription(Groups, self.group_states_topic_, self.groups_callback, 10)
        self.create_subscription(Odometry, self.odom_topic_, self.odom_callback, 10)
        self.create_subscription(Int32, self.collision_counter_topic_, self.collision_counter_callback, 10)

        # ROS2 service
        self.srv_ = self.create_service(SetReset, 'save_metrics', self.save_data)
        
        # ROS2 client 
        self.timer = self.create_timer(self.hz_, self.measure_values)

    def measure_values(self):
        if(self.goal_available_):
            if self.agent_states_ is not None:
                self.record_metrics.step_ += 1.0
                self.get_logger().info("Saving sample data number: {}".format(self.record_metrics.step_))
                self.record_metrics.add_sii(self.agent_states_, self.robot_position_)
                self.record_metrics.add_sgi(self.group_states_, self.robot_position_)
                self.record_metrics.add_rmi(self.agent_states_, self.robot_velocities_, self.robot_position_)
                if self.past_robot_position_ is not None:
                    self.record_metrics.add_path_irregularity(self.robot_position_, self.past_robot_position_)
                    self.record_metrics.add_acc_per_segment(self.robot_velocities_, self.past_robot_velocities_, 
                                                            self.robot_position_, self.past_robot_position_)

        self.past_robot_position_ = self.robot_position_
        self.past_robot_velocities_ = self.robot_velocities_
    
    '''
     ROS2 Subscribers
    '''
    def goal_reached_callback(self, msg: Bool):
        # Receives if the robot has reached or not the goal
        if msg.data:
            self.goal_reached_ = 1

    def goal_in_collision_callback(self, msg: Bool):
        # Receives if the robot is in collision or not at the goal
        if msg.data:
            self.goal_collision = 1
        else:
            self.goal_collision = 0
    
    def goal_in_occlusion_callback(self, msg: Bool):
        # Receives if the robot is in collision or not at the goal
        if msg.data:
            self.goal_occlusion = 1
        else:
            self.goal_occlusion = 0

    def goal_is_occluding_callback(self, msg: Bool):
        # Receives if the robot is in collision or not at the goal
        if msg.data:
            self.goal_occluding = 1
        else:
            self.goal_occluding = 0

    def cpu_callback(self, msg: Float32):
        # Listens to the CPU power used by the navigation system
        self.current_cpu_ = msg.data

    def collision_counter_callback(self, msg: Int32):
        # Listens to the amount of collisions happening by an external node.
        self.collision_counter_ = msg.data

    def num_nodes_callback(self, msg: Int32):
        # Listens to the number of nodes sampled for the case of sampling based techniques
        self.current_num_nodes_ = msg.data

    def odom_callback(self, odom: Odometry):
        # Listens to the odometry of the robot.
        self.robot_position_ = odom.pose
        self.robot_velocities_ = odom.twist

    def groups_callback(self, groups: Groups):
        # Listens to the states of social groups
        self.group_states_ = groups.groups

    def agents_callback(self, agents: AgentStates):
        # Listens to the states of social agents
        self.agent_states_ = agents.agent_states
    
    def goal_callback(self, goal_available: Bool):
        # Listens to check if the navigation query is already available.
        self.goal_available_ = goal_available.data

    # ros2 service call /save_metrics social_nav_msgs/srv/SetReset "{data: true}"

    '''
    ROS2 client to save recorded metrics
    '''
    def save_data(self, request: SetReset.Request, response: SetReset.Response):
        if(request.data):
            # Save and format data
            self.record_metrics.reached_ = self.goal_reached_
            self.record_metrics.goal_in_collision_ = self.goal_collision
            self.record_metrics.goal_in_occlusion = self.goal_occlusion
            self.record_metrics.goal_is_occluding = self.goal_occluding
            self.record_metrics.total_time_ = request.total_time
            self.get_logger().info("Sample data number before formatting: {}".format(self.record_metrics.step_))
            labels, data = self.record_metrics.format_data()
            self.get_logger().info("Sample data number after formatting: {}".format(self.record_metrics.step_))
            self.save_to_file(labels, data)

            # Reset values
            self.goal_reached_ = 0
            self.goal_collision = 0
            self.goal_occlusion = 0
            self.goal_occluding = 0
            self.current_cpu_ = 0.0
            self.agent_states_ = None
            self.group_states_ = None
            self.robot_position_ = None
            self.goal_available_= False
            self.collision_counter_ = 0
            self.current_num_nodes_ = 0.0
            self.robot_velocities_ = None
            self.past_robot_position_ = None
            self.past_robot_velocities_ = None

            # Send resonse
            response.success = True
            response.message = "The metrics for this run have been saved"
            return response
    
    def save_to_file(self, labels_, data_):
        # Function used to save data to file
        is_empty = (not os.path.exists(self.path)) or (os.path.getsize(self.path) == 0)

        with open(self.path, "a", encoding="utf-8") as f:
            if is_empty:
                f.write(labels_.rstrip("\n") + "\n")
            f.write(data_.rstrip("\n") + "\n")

def main(args=None):
    rclpy.init(args=args)
    metrics_manager = MetricsManager()

    rclpy.spin(metrics_manager)
    metrics_manager.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
