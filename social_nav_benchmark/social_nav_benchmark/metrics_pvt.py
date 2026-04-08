#!/usr/bin/env python3

import math
from tf_transformations import euler_from_quaternion
import numpy as np
from datetime import datetime

class Metrics:
    def __init__(self):
        self.id_ = 1
        self.reached_ = 0
        self.goal_in_collision_ = 0
        self.goal_in_occlusion = 0
        self.goal_is_occluding = 0
        self.total_average_cpu_ = 0.0
        self.collisions_ = 0.0
        self.total_time_ = 0.0
        self.total_rmi_ = 0.0
        self.total_sgi_ = 0.0
        self.total_sii_ = 0.0
        self.total_path_irreg_ = 0.0
        self.total_acc_per_segment = 0.0
        self.path_length_ = 0.0
        self.total_num_nodes_ = 0.0

        self.hz_pvt_ = 0.0
        self.step_ = 0.0

        # ? RELATIVE MOTION INDEX
        self.rmi_value = (
            lambda v_r, beta, v_a, alpha, x_agent, y_agent, x_robot, y_robot: (
                (2 + v_r * np.cos(beta) + v_a * np.cos(alpha)) / 
                (np.sqrt( math.pow(x_agent - x_robot, 2) + math.pow(y_agent - y_robot, 2)))
            )
        )

        # ? SOCIAL INDIVIDUAL INDEX
        self.d_c = 1.2
        self.sigma_p = self.d_c / 2
        self.final_sigma = math.sqrt(2) * self.sigma_p
        self.sii_value = lambda x_agent, y_agent, x_robot, y_robot: (
            math.pow(
                math.e,
                -(
                    math.pow((x_robot - x_agent) / (self.final_sigma), 2)
                    + math.pow((y_robot - y_agent) / (self.final_sigma), 2)
                ),
            )
        )

        # ? SOCIAL GROUP INDEX
        self.sgi_value = lambda r_group, x_group, y_group, x_robot, y_robot: (
            math.pow(
                math.e,
                -(
                    math.pow((x_robot - x_group) / (math.sqrt(2) *(r_group/2)), 2)
                    + math.pow((y_robot - y_group) / (math.sqrt(2) *(r_group/2)), 2)
                ),
            )
        )

    def format_data(self):
        labels_ = ['test_number','time','goal_reached', 'goal_in_collision', 'goal_in_occlusion', 
                   'goal_is_occluding','average_sii','average_rmi',
                   'average_sgi','total_time','average_cpu','collision_counter',
                   'num_nodes','path_irregularity','acc_per_segment','path_length'
                   ]
        labels_ = ", ".join(str(x) for x in labels_)

        now = datetime.now()
        dt_string = now.strftime("%d/%m/%Y %H:%M:%S")

        self.total_time_ = round(self.total_time_, 4)
        self.collisions_ = round(self.collisions_, 4)
        self.path_length_ = round(self.path_length_, 4)
        self.total_sii_ = self.total_sii_/self.step_
        self.total_sii_ = round(self.total_sii_, 4)
        self.total_rmi_ = self.total_rmi_/self.step_
        self.total_rmi_ = round(self.total_rmi_, 4)
        self.total_sgi_ = self.total_sgi_/self.step_
        self.total_sgi_ = round(self.total_sgi_, 4)
        self.total_path_irreg_ = self.total_path_irreg_/self.step_
        self.total_path_irreg_ = round(self.total_path_irreg_, 4)
        self.total_num_nodes_ = self.total_num_nodes_/self.step_
        self.total_num_nodes_ = round(self.total_num_nodes_, 4)
        self.total_average_cpu_ = self.total_average_cpu_/self.step_
        self.total_average_cpu_ = round(self.total_average_cpu_, 4)
        self.total_acc_per_segment = self.total_acc_per_segment/self.step_
        self.total_acc_per_segment = round(self.total_acc_per_segment, 4)


        data_ = [self.id_, dt_string, self.reached_, self.goal_in_collision_, 
                 self.goal_in_occlusion, self.goal_is_occluding, self.total_sii_, 
                 self.total_rmi_, self.total_sgi_, self.total_time_, self.total_average_cpu_, 
                 self.collisions_, self.total_num_nodes_, self.total_path_irreg_, 
                 self.total_acc_per_segment, self.path_length_
                ]
        
        result_ = ", ".join(str(x) for x in data_)

        self.id_ += 1
        self.step_ = 0.0
        self.reached_ = 0
        self.goal_in_collision_ = 0
        self.goal_in_occlusion = 0
        self.goal_is_occluding = 0
        self.total_average_cpu_ = 0.0
        self.collisions_ = 0.0
        self.total_time_ = 0.0
        self.total_rmi_ = 0.0
        self.total_sgi_ = 0.0
        self.total_sii_ = 0.0
        self.total_path_irreg_ = 0.0
        self.total_acc_per_segment = 0.0
        self.path_length_ = 0.0
        self.total_num_nodes_ = 0.0

        return [labels_, result_]

    def add_rmi(self, agent_states_, robot_velocities_, robot_position_):
        """Calculates the relative motion index according to the robot
        and surrounding social agents."""
        last_rmi = 0

        for agent in agent_states_:
            v_r = np.sqrt(
                math.pow(robot_velocities_.twist.linear.x, 2)
                + math.pow(robot_velocities_.twist.linear.y, 2)
            )

            beta = math.atan2(
                agent.pose.position.y - robot_position_.pose.position.y,
                agent.pose.position.x - robot_position_.pose.position.x,
            )

            if beta < 0:
                beta = 2 * math.pi + beta

            quaternion = (
                robot_position_.pose.orientation.x,
                robot_position_.pose.orientation.y,
                robot_position_.pose.orientation.z,
                robot_position_.pose.orientation.w,
            )

            euler = euler_from_quaternion(quaternion)
            yaw = euler[2]

            if yaw < 0:
                yaw = 2 * math.pi + yaw

            if beta > (yaw + math.pi):
                beta = abs(yaw + 2 * math.pi - beta)
            elif yaw > (beta + math.pi):
                beta = abs(beta + 2 * math.pi - yaw)
            else:
                beta = abs(beta - yaw)

            v_a = np.sqrt(
                math.pow(agent.twist.linear.x, 2) + math.pow(agent.twist.linear.y, 2)
            )

            alpha = math.atan2(
                robot_position_.pose.position.y - agent.pose.position.y,
                robot_position_.pose.position.x - agent.pose.position.x,
            )

            if alpha < 0:
                alpha = 2 * math.pi + alpha

            quaternion = [
                agent.pose.orientation.x,
                agent.pose.orientation.y,
                agent.pose.orientation.z,
                agent.pose.orientation.w,
            ]
            euler = euler_from_quaternion(quaternion)
            yaw = euler[2]

            if yaw < 0:
                yaw = 2 * math.pi + yaw

            if alpha > (yaw + math.pi):
                alpha = abs(yaw + 2 * math.pi - alpha)
            elif yaw > (alpha + math.pi):
                alpha = abs(alpha + 2 * math.pi - yaw)
            else:
                alpha = abs(alpha - yaw)

            current_rmi = self.rmi_value(
                v_r,
                beta,
                v_a,
                alpha,
                agent.pose.position.x,
                agent.pose.position.y,
                robot_position_.pose.position.x,
                robot_position_.pose.position.y,
            )

            if current_rmi > last_rmi:
                last_rmi = current_rmi

        self.total_rmi_+= last_rmi

    def add_sgi(self, group_states_, robot_position_):
        """Calculates the social group index according to the robot
        and surrounding social agents."""
        last_sgi = 0
        current_sgi = 0
        for group in group_states_:
            current_sgi = self.sgi_value(
                group.max_radius,
                group.centroid.position.x,
                group.centroid.position.y,
                robot_position_.pose.position.x,
                robot_position_.pose.position.y,
            )
            if current_sgi > last_sgi:
                last_sgi = current_sgi

        self.total_sgi_ += last_sgi
    
    def add_sii(self, agent_states_, robot_position_):
        """Calculates the social individual index according to the robot
        and surrounding social agents."""
        last_sii = 0
        current_sii = 0
        for agent in agent_states_:
            current_sii = self.sii_value(
                agent.pose.position.x,
                agent.pose.position.y,
                robot_position_.pose.position.x,
                robot_position_.pose.position.y,
            )
            if current_sii > last_sii:
                last_sii = current_sii

        self.total_sii_ += last_sii

    def add_path_irregularity(self, robot_position_, past_robot_position_):
        """Calculates path irrgularity at an specific time"""

        distance_change = math.sqrt(
            math.pow(
                past_robot_position_.pose.position.x
                - robot_position_.pose.position.x,
                2,
            )
            + math.pow(
                past_robot_position_.pose.position.y
                - robot_position_.pose.position.y,
                2,
            )
        )

        old_q = (
            past_robot_position_.pose.orientation.x,
            past_robot_position_.pose.orientation.y,
            past_robot_position_.pose.orientation.z,
            past_robot_position_.pose.orientation.w,
        )

        old_angle = euler_from_quaternion(old_q)[2]

        new_q = (
            robot_position_.pose.orientation.x,
            robot_position_.pose.orientation.y,
            robot_position_.pose.orientation.z,
            robot_position_.pose.orientation.w,
        )

        new_angle = euler_from_quaternion(new_q)[2]

        angle_change = abs(
            min((2 * math.pi) - abs(old_angle - new_angle), abs(old_angle - new_angle))
        )

        path_irregularity = 0.0
        if distance_change < 0.001:
            distance_change = 0.001
            path_irregularity = float(angle_change / distance_change)
        else:
            path_irregularity = float(angle_change / distance_change)

        if path_irregularity > 10:
            path_irregularity = 10

        self.total_path_irreg_ += path_irregularity

    def add_acc_per_segment(self, robot_velocities_, past_robot_velocities_, robot_position_, past_robot_position_):
        acceleration_x = (
            past_robot_velocities_.twist.linear.x
            - robot_velocities_.twist.linear.x
        ) / self.hz_pvt_
        acceleration_y = (
            past_robot_velocities_.twist.linear.y
            - robot_velocities_.twist.linear.y
        ) / self.hz_pvt_

        res_acceleration = math.sqrt(
            math.pow(acceleration_x, 2) + math.pow(acceleration_y, 2)
        )

        distance_change = math.sqrt(
            math.pow(
                past_robot_position_.pose.position.x
                - robot_position_.pose.position.x,
                2,
            )
            + math.pow(
                past_robot_position_.pose.position.y
                - robot_position_.pose.position.y,
                2,
            )
        )

        self.path_length_ += distance_change

        acc_per_segment = 0.0
        if distance_change > 0.001:
            acc_per_segment = float(res_acceleration / distance_change)

        if acc_per_segment > 30:
            acc_per_segment = 30

        self.total_acc_per_segment += acc_per_segment