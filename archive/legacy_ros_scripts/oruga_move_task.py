#!/usr/bin/env python
# -*- coding: utf-8 -*-

import rospy
from geometry_msgs.msg import Twist
import math
from enum import Enum

class Phase(Enum):
    WAIT_FEEDBACK = 0
    FORWARD = 1
    ROTATE = 2
    STOP = 3
    DONE = 4

class OrugaMoveTask(object):
    def __init__(self):
        # Parámetros (ajustables por rosparam)
        self.dist_target = rospy.get_param("~dist_target", 2.0)        # metros
        self.angle_target_deg = rospy.get_param("~angle_target_deg", 90.0)  # grados
        self.v_forward = rospy.get_param("~v_forward", 0.2)            # m/s
        self.w_rotate = rospy.get_param("~w_rotate", 0.6)              # rad/s (signo +: CCW)
        self.dist_tol = rospy.get_param("~dist_tol", 0.02)             # m
        self.angle_tol_deg = rospy.get_param("~angle_tol_deg", 2.0)    # deg
        self.max_forward_time = rospy.get_param("~max_forward_time", 30.0)  # s
        self.max_rotate_time  = rospy.get_param("~max_rotate_time", 20.0)   # s
        self.cmd_rate_hz = rospy.get_param("~cmd_rate_hz", 20.0)

        # Estado
        self.phase = Phase.WAIT_FEEDBACK
        self.have_feedback = False
        self.last_time = None
        self.dist_acc = 0.0          # integración de v (m)
        self.yaw_acc = 0.0           # integración de omega (rad)
        self.forward_elapsed = 0.0
        self.rotate_elapsed  = 0.0

        # ROS I/O
        self.pub_cmd = rospy.Publisher("/cmd_vel", Twist, queue_size=10)
        rospy.Subscriber("/oruga/vel", Twist, self.vel_cb)

        self.rate = rospy.Rate(self.cmd_rate_hz)
        rospy.on_shutdown(self.stop_robot)

        # Objetivos en rad
        self.angle_target = math.radians(self.angle_target_deg)
        self.angle_tol = math.radians(self.angle_tol_deg)

        rospy.loginfo("oruga_move_task: distancia objetivo=%.3f m, giro=%.1f deg",
                      self.dist_target, self.angle_target_deg)

    def vel_cb(self, msg):
        # Medición del robot (feedback)
        now = rospy.Time.now()
        if self.last_time is None:
            self.last_time = now
            self.have_feedback = True
            return

        dt = (now - self.last_time).to_sec()
        self.last_time = now

        # Integración de velocidades medidas
        v = msg.linear.x
        w = msg.angular.z
        self.dist_acc += v * dt
        self.yaw_acc  += w * dt

        # Acumular tiempo en fase actual
        if self.phase == Phase.FORWARD:
            self.forward_elapsed += dt
        elif self.phase == Phase.ROTATE:
            self.rotate_elapsed += dt

    def stop_robot(self):
        # Publica un Twist cero
        t = Twist()
        self.pub_cmd.publish(t)
        rospy.sleep(0.05)
        self.pub_cmd.publish(t)

    def send_cmd(self, v, w):
        t = Twist()
        t.linear.x = v
        t.angular.z = w
        self.pub_cmd.publish(t)

    def run(self):
        # Espera feedback antes de empezar
        wait_deadline = rospy.Time.now() + rospy.Duration(5.0)
        while not rospy.is_shutdown() and not self.have_feedback and rospy.Time.now() < wait_deadline:
            rospy.logwarn_throttle(2.0, "Esperando feedback en /oruga/vel...")
            self.send_cmd(0.0, 0.0)
            self.rate.sleep()

        if not self.have_feedback:
            rospy.logwarn("No llega feedback; ejecutando a ciegas con tiempos.")
            # Aun sin feedback, seguimos con tiempos como respaldo
            self.last_time = rospy.Time.now()

        self.phase = Phase.FORWARD
        self.forward_elapsed = 0.0
        self.rotate_elapsed = 0.0

        while not rospy.is_shutdown() and self.phase != Phase.DONE:
            if self.phase == Phase.FORWARD:
                # Condición usando feedback si está disponible
                dist_ok = (abs(self.dist_acc - self.dist_target) <= self.dist_tol) if self.have_feedback else False
                time_ok = (self.forward_elapsed >= self.dist_target / max(self.v_forward, 1e-6))  # respaldo por tiempo

                if dist_ok or (not self.have_feedback and time_ok) or (self.forward_elapsed > self.max_forward_time):
                    self.send_cmd(0.0, 0.0)
                    rospy.loginfo("Fase FORWARD completada: dist=%.3f m (t=%.2f s)", self.dist_acc, self.forward_elapsed)
                    self.phase = Phase.ROTATE
                    # Reiniciar contadores de fase rotación
                    self.rotate_elapsed = 0.0
                else:
                    self.send_cmd(self.v_forward, 0.0)

            elif self.phase == Phase.ROTATE:
                # Buscamos acumular +angle_target (CCW). Ajusta signo si quieres giro CW.
                angle_ok = (abs(self.yaw_acc - self.angle_target) <= self.angle_tol) if self.have_feedback else False
                time_ok = (self.rotate_elapsed >= abs(self.angle_target) / max(abs(self.w_rotate), 1e-6))

                if angle_ok or (not self.have_feedback and time_ok) or (self.rotate_elapsed > self.max_rotate_time):
                    self.send_cmd(0.0, 0.0)
                    rospy.loginfo("Fase ROTATE completada: yaw=%.2f deg (t=%.2f s)",
                                  math.degrees(self.yaw_acc), self.rotate_elapsed)
                    self.phase = Phase.STOP
                else:
                    self.send_cmd(0.0, self.w_rotate)

            elif self.phase == Phase.STOP:
                self.send_cmd(0.0, 0.0)
                rospy.sleep(0.5)
                self.phase = Phase.DONE
                rospy.loginfo("Tarea completada. Dist=%.3f m, Yaw=%.1f deg",
                              self.dist_acc, math.degrees(self.yaw_acc))

            self.rate.sleep()

        # Asegura paro al salir
        self.stop_robot()

if __name__ == "__main__":
    rospy.init_node("oruga_move_task")
    OrugaMoveTask().run()
