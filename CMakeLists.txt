cmake_minimum_required(VERSION 3.0.2)
project(social_nav_benchmark)

## Compile as C++11, supported in ROS Kinetic and newer
# add_compile_options(-std=c++11)

## Find catkin macros and libraries
## if COMPONENTS list like find_package(catkin REQUIRED COMPONENTS xyz)
## is used, also find other catkin packages
find_package(catkin REQUIRED COMPONENTS
  actionlib
  actionlib_msgs
  nav_msgs
  pedsim_gazebo_plugin
  pedsim_msgs
  roscpp
  rospy
  sensor_msgs
  std_msgs
  tf
  tf2
  tf2_ros
)


catkin_package(
#  INCLUDE_DIRS include
#  LIBRARIES social_nav_benchmark
#  CATKIN_DEPENDS actionlib actionlib_msgs nav_msgs pedsim_gazebo_plugin pedsim_ros roscpp rospy sensor_msgs std_msgs tf tf2 tf2_ros
#  DEPENDS system_lib
)


include_directories(
# include
  ${catkin_INCLUDE_DIRS}
)

