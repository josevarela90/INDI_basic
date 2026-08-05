# This file is normally a symlink to the system catkin toplevel CMakeLists.txt.
# Run the following inside software/ros1_ws/src on the target ROS 1 machine:
#   ln -s /opt/ros/$ROS_DISTRO/share/catkin/cmake/toplevel.cmake CMakeLists.txt
cmake_minimum_required(VERSION 3.0.2)
include(/opt/ros/$ENV{ROS_DISTRO}/share/catkin/cmake/toplevel.cmake)
