cmake_minimum_required(VERSION 3.0.2)
project(oruga_control)

add_compile_options(-std=c++11 -Wall -Wextra)

find_package(catkin REQUIRED COMPONENTS
  geometry_msgs
  roscpp
  rospy
  std_msgs
)
find_package(Boost REQUIRED COMPONENTS system)

catkin_package(CATKIN_DEPENDS geometry_msgs roscpp rospy std_msgs)

include_directories(${catkin_INCLUDE_DIRS} ${Boost_INCLUDE_DIRS})

add_executable(oruga_base_node src/oruga_base_node.cpp)
add_dependencies(oruga_base_node ${catkin_EXPORTED_TARGETS})
target_link_libraries(oruga_base_node ${catkin_LIBRARIES} ${Boost_LIBRARIES})

catkin_install_python(
  PROGRAMS scripts/indi_ctrl.py
  DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION}
)

install(TARGETS oruga_base_node
  RUNTIME DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION}
)
install(DIRECTORY launch/
  DESTINATION ${CATKIN_PACKAGE_SHARE_DESTINATION}/launch
)
