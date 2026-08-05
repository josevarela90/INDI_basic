#!/usr/bin/env python
# -*- coding: utf-8 -*-

import rospy
from geometry_msgs.msg import Twist
import math

class OrugaSimpleTask:
    def __init__(self):
        # ---- Parámetros ajustables ----
        self.feedback_topic = rospy.get_param("~feedback_topic", "/body_speed_meas")
        self.dist_target    = float(rospy.get_param("~dist_target", 4.0))            # m
        self.angle_target   = math.radians(float(rospy.get_param("~angle_deg", 90))) # rad (+CCW)
        self.v_forward      = float(rospy.get_param("~v_forward", 0.20))             # m/s
        self.w_rotate       = float(rospy.get_param("~w_rotate", 0.7))               # rad/s
        self.dist_tol       = float(rospy.get_param("~dist_tol", 0.05))              # m
        self.angle_tol      = math.radians(float(rospy.get_param("~angle_tol_deg", 3.0)))
        self.rate_hz        = float(rospy.get_param("~rate_hz", 30.0))               # Hz
        self.max_fwd_time   = float(rospy.get_param("~max_forward_time", 40.0))      # s
        self.max_rot_time   = float(rospy.get_param("~max_rotate_time", 25.0))       # s

        # ---- Estado ----
        self.phase = "FORWARD"
        self.last_time = None
        self.have_feedback = False
        self.dist_acc = 0.0
        self.yaw_acc  = 0.0
        self.fwd_elapsed = 0.0
        self.rot_elapsed = 0.0

        # ---- ROS I/O ----
        self.pub_cmd = rospy.Publisher("/cmd_vel", Twist, queue_size=10)
        rospy.Subscriber(self.feedback_topic, Twist, self.feedback_cb)
        self.rate = rospy.Rate(self.rate_hz)
        rospy.on_shutdown(self.stop_robot)

        rospy.loginfo("Tarea: avanzar %.2f m y girar %+0.1f° CCW (v=%.2f m/s, w=%.2f rad/s)",
                      self.dist_target, math.degrees(self.angle_target), self.v_forward, self.w_rotate)

    def feedback_cb(self, msg):
        now = rospy.Time.now()
        if self.last_time is None:
            self.last_time = now
            self.have_feedback = True
            return
        dt = (now - self.last_time).to_sec()
        self.last_time = now
        self.have_feedback = True

        # Integra SOLO en la fase activa
        if self.phase == "FORWARD":
            self.dist_acc += msg.linear.x * dt
            self.fwd_elapsed += dt
        elif self.phase == "ROTATE":
            self.yaw_acc  += msg.angular.z * dt
            self.rot_elapsed += dt

    def stop_robot(self):
        z = Twist()
        self.pub_cmd.publish(z)
        rospy.sleep(0.05)
        self.pub_cmd.publish(z)

    def send(self, v, w):
        t = Twist()
        t.linear.x  = v
        t.angular.z = w
        self.pub_cmd.publish(t)

    def run(self):
        # Pequeña espera para ver si llega feedback
        startup_deadline = rospy.Time.now() + rospy.Duration(2.0)
        while not rospy.is_shutdown() and rospy.Time.now() < startup_deadline and not self.have_feedback:
            rospy.logwarn_throttle(1.0, "Esperando feedback en %s ...", self.feedback_topic)
            self.send(0.0, 0.0)
            self.rate.sleep()

        # Si no hay feedback, usamos cronómetro
        if not self.have_feedback:
            rospy.logwarn("No hay feedback (%s). Usaré control por tiempo como respaldo.", self.feedback_topic)
            self.last_time = rospy.Time.now()

        # Tiempos objetivos por respaldo temporal
        fwd_time_target = self.dist_target / max(self.v_forward, 1e-6)
        rot_time_target = abs(self.angle_target) / max(abs(self.w_rotate), 1e-6)

        # Bucle principal
        while not rospy.is_shutdown():
            if self.phase == "FORWARD":
                if self.have_feedback:
                    done = (self.dist_acc >= self.dist_target - self.dist_tol) or (self.fwd_elapsed > self.max_fwd_time)
                else:
                    # respaldo temporal si no llega feedback
                    self.fwd_elapsed = (rospy.Time.now() - self.last_time).to_sec()
                    done = (self.fwd_elapsed >= fwd_time_target) or (self.fwd_elapsed > self.max_fwd_time)

                if done:
                    rospy.loginfo("FORWARD OK: dist=%.3f m, t=%.2f s", self.dist_acc, self.fwd_elapsed)
                    self.stop_robot()
                    self.phase = "ROTATE"
                    self.last_time = rospy.Time.now()
                    # reset de acumuladores de la siguiente fase
                    self.yaw_acc = 0.0
                    self.rot_elapsed = 0.0
                    rospy.sleep(0.2)
                else:
                    self.send(self.v_forward, 0.0)

            elif self.phase == "ROTATE":
                if self.have_feedback:
                    done = (abs(self.yaw_acc - self.angle_target) <= self.angle_tol) or (self.rot_elapsed > self.max_rot_time)
                else:
                    self.rot_elapsed = (rospy.Time.now() - self.last_time).to_sec()
                    done = (self.rot_elapsed >= rot_time_target) or (self.rot_elapsed > self.max_rot_time)

                if done:
                    rospy.loginfo("ROTATE OK: yaw=%.1f deg, t=%.2f s",
                                  math.degrees(self.yaw_acc), self.rot_elapsed)
                    self.stop_robot()
                    self.phase = "DONE"
                    rospy.loginfo("Tarea completada ✅")
                else:
                    # signo + = CCW
                    w_cmd = self.w_rotate if self.angle_target >= 0.0 else -self.w_rotate
                    self.send(0.0, w_cmd)

            elif self.phase == "DONE":
                self.stop_robot()
                break

            self.rate.sleep()

if __name__ == "__main__":
    rospy.init_node("oruga_simple_task")
    OrugaSimpleTask().run()

