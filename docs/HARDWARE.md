# Hardware description

## Mechanical platform

The body uses CNC-cut MDF panels and additively manufactured arm and gripper
parts. The modular head, torso and base can be accessed separately for
maintenance. The tracked drive supports differential motion and in-place turns.

## Electrical subsystems

- NVIDIA Jetson Nano for the GUI, speech services and ROS nodes.
- Arduino Uno for serial communication, encoder acquisition and PID control.
- Two DFRobot FIT0521 12 V DC geared motors with encoders.
- Two 4S 2.2 Ah LiPo batteries and a regulated 12 V rail.
- DS3230 servo for head tilt.
- EVICIV 8-inch touchscreen, microphone, 12 W speaker and USB webcam.

## Parameters used in the supplied ROS node

| Parameter | Value |
|---|---:|
| Wheel radius `r` | 0.027 m |
| Half-track spacing `b` | 0.095 m |
| Serial rate | 115200 bit/s |
| Feedback request period | 100 ms |
| Command timeout | 0.5 s |

Verify all dimensions and electrical limits on the physical platform before use.
