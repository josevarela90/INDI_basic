# ROS 1 workspace

The workspace contains the `oruga_control` package:

- `oruga_base_node`: body-to-wheel kinematics and serial communication.
- `indi_ctrl.py`: predefined motion behaviors driven by `/indi_command`.

Build with `catkin_make`, source `devel/setup.bash`, and launch with
`roslaunch oruga_control oruga_bringup.launch`.
