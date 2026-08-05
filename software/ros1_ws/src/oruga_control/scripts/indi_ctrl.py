#!/usr/bin/env python
# -*- coding: utf-8 -*-

import threading
import rospy
import math
from geometry_msgs.msg import Twist
from std_msgs.msg import Int32

# Python 2/3 compatible import
try:
    from queue import Queue, Empty
except ImportError:
    from Queue import Queue, Empty

v_meas = 0.0
w_meas = 0.0

cmd_queue = Queue(maxsize=20)   # commands received on /indi_command
cmd_pub = None                  # publisher for /cmd_vel
running = True                  # para terminar hilos si ROS baja
stop_requested = False          # bandera de parada inmediata
stop_lock = threading.Lock()    # lock para acceso seguro

def vel_cb(msg):
    global v_meas, w_meas
    v_meas = msg.linear.x
    w_meas = msg.angular.z

def mode_cb(msg):
    """Callback: encola cada comando recibido (0/1/2)."""
    global stop_requested
    if msg.data == 0:
        with stop_lock:
            stop_requested = True   # pedir stop inmediato
        rospy.loginfo("Recibido modo=0 -> STOP inmediato")
    try:
        cmd_queue.put_nowait(msg.data)
        rospy.loginfo("Encolado comando modo=%d", msg.data)
    except:
        rospy.logwarn("Cola llena: se descarta comando modo=%d", msg.data)

def check_stop():
    """Devuelve True si se pidió STOP."""
    with stop_lock:
        return stop_requested

def clear_stop():
    """Resetea la bandera STOP."""
    global stop_requested
    with stop_lock:
        stop_requested = False

def run_mov1():
    global v_meas, w_meas, cmd_pub

    rate = rospy.Rate(20)
    twist = Twist()

    x, y, theta = 0.0, 0.0, 0.0
    t_prev = rospy.Time.now().to_sec()

    # --- Paso 1: Control de giro ---
    theta_d = -1.95708
    Kp_rot = 1.75
    rospy.loginfo("Controlando giro hasta %.2f rad", theta_d)

    while not rospy.is_shutdown() and abs(theta - theta_d) > 0.02:
        if check_stop():  # 🚨 chequeo de stop
            rospy.logwarn("STOP recibido durante run_mov1 (giro)")
            break

        t_now = rospy.Time.now().to_sec()
        dt = t_now - t_prev
        t_prev = t_now

        theta += w_meas * dt
        err = theta_d - theta
        twist.linear.x = 0.0
        twist.angular.z = Kp_rot *math.tanh(1.5*err)
        cmd_pub.publish(twist)

        rate.sleep()

    cmd_pub.publish(Twist())
    rospy.sleep(0.2)

    # --- Paso 2: Avance ---
    dist_d = 2
    Kp_lin = 0.25
    Kp_heading = 1.0
    rospy.loginfo("Controlando avance de %.2f m...", dist_d)

    s = 0.0
    t_prev = rospy.Time.now().to_sec()

    while not rospy.is_shutdown() and abs(dist_d - s) > 0.05:
        if check_stop():  # 🚨 chequeo de stop
            rospy.logwarn("STOP recibido durante run_mov1 (avance)")
            break

        t_now = rospy.Time.now().to_sec()
        dt = t_now - t_prev
        t_prev = t_now

        theta += w_meas * dt
        x += v_meas * dt * math.cos(theta)
        y += v_meas * dt * math.sin(theta)
        s += abs(v_meas) * dt
        rospy.loginfo("dist=%-2f", s)
        #s = (x**2 + y**2)**0.5
        #rospy.loginfo("dist=%-2f", s)
        err_dist = dist_d - s
        err_heading = theta_d - theta

        twist.linear.x = Kp_lin * math.tanh(1.5*err_dist)
        twist.angular.z = Kp_heading * math.tanh(1.5*err_heading)
        cmd_pub.publish(twist)

        rate.sleep()

    cmd_pub.publish(Twist())
    rospy.loginfo("Avance completado. Pose final: x=%.2f, y=%.2f, theta=%.2f rad",
                  x, y, theta)
def run_mov2():
    global v_meas, w_meas, cmd_pub

    rate = rospy.Rate(20)
    twist = Twist()

    x, y, theta = 0.0, 0.0, 0.0
    t_prev = rospy.Time.now().to_sec()

    rospy.loginfo("Iniciando giro horario de 90 grados...")
    while not rospy.is_shutdown() and theta > -1.5708:
        if check_stop():  # 🚨 chequeo de stop
            rospy.logwarn("STOP recibido durante run_mov2 (giro)")
            break

        t_now = rospy.Time.now().to_sec()
        dt = t_now - t_prev
        t_prev = t_now

        theta += w_meas * dt
        twist.linear.x = 0.0
        twist.angular.z = -0.9
        cmd_pub.publish(twist)

        rate.sleep()

    cmd_pub.publish(Twist())
    rospy.sleep(0.2)

    rospy.loginfo("Iniciando avance  Sin Control...")
    s = 0.0
    t_prev = rospy.Time.now().to_sec()

    while not rospy.is_shutdown() and s < 5.0:
        if check_stop():  # 🚨 chequeo de stop
            rospy.logwarn("STOP recibido durante run_mov2 (avance)")
            break

        t_now = rospy.Time.now().to_sec()
        dt = t_now - t_prev
        t_prev = t_now

        x += v_meas * dt * math.cos(theta)
        y += v_meas * dt * math.sin(theta)
        s = (x**2 + y**2)**0.5

        twist.linear.x = 0.15
        twist.angular.z = 0.0
        cmd_pub.publish(twist)

        rate.sleep()

    cmd_pub.publish(Twist())
    rospy.loginfo("run_mov2 finalizado")

def worker_loop():
    global running
    while running and not rospy.is_shutdown():
        try:
            mode = cmd_queue.get(timeout=0.5)
        except Empty:
            continue

        rospy.loginfo("Procesando comando modo=%d", mode)

        if mode == 0:
            rospy.loginfo("Modo 0 -> detener.")
            cmd_pub.publish(Twist())
            clear_stop()  # reset stop al finalizar
        elif mode == 1:
            clear_stop()
            run_mov1()
        elif mode == 2:
            clear_stop()
            run_mov2()
        else:
            rospy.logwarn("Modo desconocido: %d", mode)

        cmd_queue.task_done()

def main():
    global cmd_pub, running
    rospy.init_node("oruga_indi_ctrl")

    rospy.Subscriber("/oruga/vel", Twist, vel_cb, queue_size=10)
    rospy.Subscriber("/indi_command", Int32, mode_cb, queue_size=10)

    cmd_pub = rospy.Publisher("/cmd_vel", Twist, queue_size=10)

    th = threading.Thread(target=worker_loop)
    th.daemon = True
    th.start()

    rospy.loginfo("Nodo iniciado INDI control")
    rate = rospy.Rate(10)
    try:
        while not rospy.is_shutdown():
            rate.sleep()
    finally:
        running = False
        th.join(timeout=1.0)

if __name__ == "__main__":
    main()

