cmake_minimum_required(VERSION 3.8)
project(social_nav_sims)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)
find_package(rclcpp REQUIRED)
find_package(rclpy REQUIRED)
find_package(std_msgs REQUIRED)
find_package(std_srvs REQUIRED)
find_package(nav_msgs REQUIRED)
find_package(pedsim_msgs REQUIRED)
find_package(tf2 REQUIRED)
find_package(tf2_ros REQUIRED)
find_package(tf2_eigen REQUIRED)
find_package(PCL REQUIRED)
find_package(pcl_ros REQUIRED)
find_package(pcl_msgs REQUIRED)
find_package(OCTOMAP REQUIRED)
find_package(octomap_msgs REQUIRED)
find_package(laser_geometry REQUIRED)
find_package(visualization_msgs REQUIRED)
find_package(message_filters REQUIRED)
find_package(pedsim_gz_plugin REQUIRED)

include_directories(
include
SYSTEM
)

# Add links to PCL definitons and directories
include_directories(${PCL_INCLUDE_DIRS})
link_directories(${PCL_LIBRARY_DIRS})
add_definitions(${PCL_DEFINITIONS})


add_executable(odom_tf_pub src/odom_tf_pub.cpp)
ament_target_dependencies(odom_tf_pub
  rclcpp 
  nav_msgs
  geometry_msgs
  tf2
  tf2_ros
)

ament_python_install_package(${PROJECT_NAME})

install(PROGRAMS
  scripts/static_tf.py
  DESTINATION lib/${PROJECT_NAME}
)

install(DIRECTORY 
          launch 
          rviz 
          scenarios 
          config
        DESTINATION 
          share/${PROJECT_NAME}
)

install(TARGETS
  odom_tf_pub
  DESTINATION lib/${PROJECT_NAME})

# install(TARGETS
#   filtered_octomap
#   DESTINATION lib/${PROJECT_NAME})

ament_package()