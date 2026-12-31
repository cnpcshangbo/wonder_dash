cmake_minimum_required(VERSION 3.8)
project(wonder_dash_gazebo)

find_package(ament_cmake REQUIRED)

install(DIRECTORY config launch worlds DESTINATION share/${PROJECT_NAME})
install(PROGRAMS scripts/range_normalizer.py
  DESTINATION lib/${PROJECT_NAME})

if(BUILD_TESTING)
  find_package(ament_cmake_pytest REQUIRED)
  # No simulator needed, so this runs on every distro and headless CI,
  # unlike the launch test below.
  ament_add_pytest_test(test_range_normalizer
    test/test_range_normalizer.py)
  find_package(ament_cmake_ros REQUIRED)
  find_package(launch_testing_ament_cmake REQUIRED)
  # Gazebo is heavy and only validated on Jazzy/Harmonic for now; the
  # ROS_DISTRO check keeps other distros building without running it.
  if("$ENV{ROS_DISTRO}" STREQUAL "jazzy")
    add_launch_test(test/test_gazebo.launch.py TIMEOUT 600
      RUNNER "${ament_cmake_ros_DIR}/run_test_isolated.py")
  endif()
endif()

ament_package()
