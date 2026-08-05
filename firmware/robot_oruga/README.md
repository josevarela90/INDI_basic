# Arduino motor-control firmware

The firmware receives desired right/left wheel angular velocities over USB
serial, estimates wheel velocities from encoder pulses, and runs independent
PID loops for the two 12 V DC motors.

## Serial protocol

- Command frame: `I<right_rad_s>B<left_rad_s>F`
- Feedback request: `D`
- Feedback frame: `A<right_rad_s>B<left_rad_s>R`
- Baud rate: `115200`
- Feedback/control sampling interval: approximately `100 ms`

## Required libraries

- `TimerOne`
- `PID_v1`

Confirm motor pins, encoder polarity, gear ratio, and emergency-stop behavior on
a raised test stand before placing the robot on the floor.
