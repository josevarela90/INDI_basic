#!/usr/bin/env python
# -*- coding: utf-8 -*-

import rospy
from geometry_msgs.msg import Twist
from std_msgs.msg import Int32

# variables globales
v_meas = 0.0
w_meas = 0.0
mode_cmd = 0   # 0=stop, 1=mov1, 2=mov2

def vel_cb(msg):
    global v_meas, w_meas
    v_meas = msg.linear.x
    w_meas = msg.angular.z

def mode_cb(msg):
    global mode_cmd
    mode_cmd = msg.data

def main():
    rospy.init_node("oruga_indi_ctrl")

    rospy.Subscriber("/oruga/vel", Twist, vel_cb)
    rospy.Subscriber("/indi_command", Int32, mode_cb)
    pub = rospy.Publisher("/cmd_vel", Twist, queue_size=10)
    rate = rospy.Rate(10)  # 10 Hz -> 100 ms
    start_time = rospy.Time.now().to_sec()

    rospy.loginfo("Nodo oruga_mode_ctrl iniciado. Esperando comandos 0/1/2 en /oruga/cmd_mode...")

    while not rospy.is_shutdown():
        elapsed = rospy.Time.now().to_sec() - start_time
        cmd = Twist()
        # Solo imprimimos qué modo llegó
        if mode_cmd == 0:
            rospy.loginfo("Modo=0 -> Robot detenido")
        elif mode_cmd == 1:
            rospy.loginfo("Modo=1 -> Ejecutar movimiento 1")
            cmd.linear.x=0.0
        elif mode_cmd == 2:
            rospy.loginfo("Modo=2 -> Ejecutar movimiento 2")
            cmd.linear.x=0.2
        else:
            rospy.logwarn("Modo desconocido: %d", mode_cmd)

        # También imprimimos la velocidad medida
        rospy.loginfo("t=%.1f s | v_meas=%.2f m/s, w_meas=%.2f rad/s",
                      elapsed, v_meas, w_meas)
        pub.publish(cmd)
        rate.sleep()

if __name__ == "__main__":
    main()

