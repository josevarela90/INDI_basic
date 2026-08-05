#!/usr/bin/env python
# -*- coding: utf-8 -*-

import rospy
from geometry_msgs.msg import Twist

# variable global para guardar la última velocidad medida
v_meas = 0.0
w_meas = 0.0

def vel_cb(msg):
    global v_meas, w_meas
    v_meas = msg.linear.x
    w_meas = msg.angular.z

def main():
    rospy.init_node("oruga_simple_task")

    pub = rospy.Publisher("/cmd_vel", Twist, queue_size=10)
    rospy.Subscriber("/oruga/vel", Twist, vel_cb)

    rate = rospy.Rate(10)  # 10 Hz -> 100 ms
    start_time = rospy.Time.now().to_sec()

    rospy.loginfo("Iniciando tarea simple durante 10 segundos...")

    while not rospy.is_shutdown():
        elapsed = rospy.Time.now().to_sec() - start_time
        if elapsed > 10.0:
            break

        # Crear mensaje de comando
        cmd = Twist()
        cmd.linear.x = 0.2   # velocidad frontal deseada (m/s)
        cmd.angular.z = 0.0  # sin rotación

        pub.publish(cmd)

        rospy.loginfo("t=%.1f s | v_meas=%.2f m/s, w_meas=%.2f rad/s",
                      elapsed, v_meas, w_meas)

        rate.sleep()

    # detener robot al final
    cmd = Twist()
    pub.publish(cmd)
    rospy.loginfo("Tarea finalizada, robot detenido.")

if __name__ == "__main__":
    main()

