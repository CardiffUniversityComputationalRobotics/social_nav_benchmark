cmake_minimum_required(VERSION 3.5)
project(social_nav_benchmark)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

set(CMAKE_BUILD_TYPE Debug)

find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)
find_package(rclcpp REQUIRED)
find_package(std_msgs REQUIRED)
find_package(social_nav_msgs REQUIRED)
find_package(sas_msgs REQUIRED)
find_package(visualization_msgs REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(gz-transport13 REQUIRED)
find_package(gz-msgs10 REQUIRED)

ament_python_install_package(${PROJECT_NAME})

install(PROGRAMS
  social_nav_benchmark/metrics_manager.py
  DESTINATION lib/${PROJECT_NAME}
)

include_directories(
  include
  SYSTEM
)

if(BUILD_TESTING)
  find_package(ament_lint_auto REQUIRED)
  # the following line skips the linter which checks for copyrights
  # comment the line when a copyright and license is added to all source files
  set(ament_cmake_copyright_FOUND TRUE)
  # the following line skips cpplint (only works in a git repo)
  # comment the line when this package is in a git repo and when
  # a copyright and license is added to all source files
  set(ament_cmake_cpplint_FOUND TRUE)
  ament_lint_auto_find_test_dependencies()
endif()

set(dependencies
    rclcpp
    std_msgs
    gz-transport13
    gz-msgs10
    geometry_msgs
    social_nav_msgs
    sas_msgs
    visualization_msgs
)

add_executable(benchmark_manager
  src/benchmark_manager.cpp
  src/benchmark_pvt.cpp
)
ament_target_dependencies(benchmark_manager ${dependencies})

install(TARGETS
  benchmark_manager
  DESTINATION lib/${PROJECT_NAME})

add_executable(gr_publisher
  src/gr_publisher.cpp
)
ament_target_dependencies(gr_publisher ${dependencies})

install(TARGETS
  gr_publisher
  DESTINATION lib/${PROJECT_NAME})

add_executable(pose_publisher
  src/pose_publisher.cpp
)
ament_target_dependencies(pose_publisher ${dependencies})

install(TARGETS
  pose_publisher
  DESTINATION lib/${PROJECT_NAME})

add_executable(visualise_gr
  src/visualise_gr.cpp
)
ament_target_dependencies(visualise_gr ${dependencies})

install(TARGETS
  visualise_gr
  DESTINATION lib/${PROJECT_NAME})

install(DIRECTORY 
        launch 
        config 
        rviz
        results
      DESTINATION 
        share/${PROJECT_NAME}
)

ament_package()