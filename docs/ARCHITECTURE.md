# System architecture

INDI separates conversational interaction from low-level actuation. The LLM is
not allowed to generate arbitrary motor commands. The HRI application maps only
recognized, predefined intents to integer ROS commands.

## Runtime layers

1. **Interaction layer** — Kivy GUI, wake word, speech recognition, dialogue,
   text-to-speech and animated states.
2. **ROS behavior layer** — receives `/indi_command`, executes predefined
   behaviors, and publishes `/cmd_vel`.
3. **Base bridge** — converts body velocity to right/left wheel angular velocity,
   sends framed serial commands, and publishes reconstructed body velocity.
4. **Embedded control** — estimates wheel velocity from encoders and runs two PID
   loops on the Arduino Uno.

## ROS interfaces

| Topic | Type | Publisher | Subscriber | Purpose |
|---|---|---|---|---|
| `/indi_command` | `std_msgs/Int32` | HRI application | `indi_ctrl.py` | 0 stop, 1 guide route, 2 return |
| `/cmd_vel` | `geometry_msgs/Twist` | `indi_ctrl.py` | `oruga_base_node` | Desired body velocity |
| `/oruga/wheels_meas` | `geometry_msgs/Twist` | `oruga_base_node` | logging/diagnostics | Measured wheel speeds |
| `/oruga/vel` | `geometry_msgs/Twist` | `oruga_base_node` | `indi_ctrl.py` | Reconstructed linear/yaw velocity |

## Serial framing

```text
Jetson -> Arduino: I<right_rad_s>B<left_rad_s>F
Jetson -> Arduino: D                           # feedback request
Arduino -> Jetson: A<right_rad_s>B<left_rad_s>R
```

The base node implements a command timeout that sends zero wheel speed if no
recent body-velocity command is received.
