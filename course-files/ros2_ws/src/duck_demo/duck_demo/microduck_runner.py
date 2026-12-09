#!/usr/bin/env python3
# SPDX-FileCopyrightText: Copyright (c) 2025-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Microduck walking-policy runner (ROS 2 Jazzy, rclpy), for the SIL demo.

In:  /clock (use_sim_time), /imu (sensor_msgs/Imu: orientation + angular velocity of trunk_base),
     /joint_states (sensor_msgs/JointState, any joint order; matched by name),
     /cmd_vel (geometry_msgs/Twist, optional: once one arrives it replaces the fixed vx/vy/wz and heading hold),
     /policy_select (std_msgs/String, optional: "walk" | "kick_left" | "kick_right" | "fine"; the ball game's kicks;
                     "fine" = fine_policy, if given: an optional second walk policy for the line-up).
Out: /joint_command (sensor_msgs/JointState: names in policy order, absolute position targets in rad).
     header.stamp = stamp of the joint_states sample the action was computed from.

The policy is a parameter: swap `policy:=/path/to/other.onnx`. Anything with the same 61 -> 14 contract runs.
kick_left_policy / kick_right_policy (default kick_left/right.onnx next to `policy`) load if the files exist.
mirror_left (default true): with no kick_left file, kick_left runs the right-foot kick mirrored left-right
(observation and action mirrored through the robot's sagittal plane, Isaac Lab's Microduck symmetry tables).
vel_delay applies to every slot (duck_walk.onnx and kick_right.onnx were both trained with the 1-step delay).
Observation (61, mjlab order): gyro(3), projected gravity(3), q - default(14), dq(14), last action(14),
command [vx, vy, wz, head_pose(4)=0, body_pose(6)=0].  Target = default + action.

Trigger: one policy step per new joint_states sample (the sim publishes at 50 Hz on sim time), or
`trigger:=timer` for a 50 Hz ROS timer on the sim clock.
"""
import json
import math
import os
import time

import numpy as np
import onnxruntime as ort
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from geometry_msgs.msg import Twist
from sensor_msgs.msg import Imu, JointState
from std_msgs.msg import String

POLICY_JOINTS = ["left_hip_yaw", "left_hip_roll", "left_hip_pitch", "left_knee", "left_ankle",
                 "neck_pitch", "head_pitch", "head_yaw", "head_roll",
                 "right_hip_yaw", "right_hip_roll", "right_hip_pitch", "right_knee", "right_ankle"]
DEFAULT_POS = np.array([0.0, -0.08726646, -0.457924, -0.004940, 0.452984,
                        0.34906585, 0.34906585, 0.0, 0.0,
                        0.0, 0.08726646, 0.457924, 0.004940, -0.452984], dtype=np.float32)

# Left-right mirror (Isaac Lab microduck mdp/symmetry.py): swap the leg blocks, flip the signs of every leg joint
# and of head yaw/roll. Both leg blocks use the same table, so it holds for this left-first order too.
MIRROR_PERM = [9, 10, 11, 12, 13, 5, 6, 7, 8, 0, 1, 2, 3, 4]
MIRROR_SIGN = np.array([-1, -1, -1, -1, -1, 1, 1, -1, -1, -1, -1, -1, -1, -1], np.float32)


def mirror_joints(v):
    return (v[MIRROR_PERM] * MIRROR_SIGN).astype(np.float32)


def mirror_obs(obs):
    o = obs.copy()
    o[0:3] = obs[0:3] * [-1, 1, -1]      # gyro: roll and yaw rates flip
    o[3:6] = obs[3:6] * [1, -1, 1]       # gravity: y flips
    for a in (6, 20, 34):                # q - default, dq, last action
        o[a:a + 14] = mirror_joints(obs[a:a + 14])
    o[48:51] = obs[48:51] * [1, -1, -1]  # cmd vx, vy, wz
    return o


def quat_to_rot(w, x, y, z):
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
        [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
        [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)],
    ])


class MicroduckRunner(Node):
    def __init__(self):
        super().__init__("microduck_runner")
        self.declare_parameter("policy", "duck_walk.onnx")
        self.declare_parameter("vx", 0.4)
        self.declare_parameter("vy", 0.0)
        self.declare_parameter("wz", 0.0)
        self.declare_parameter("heading_hold", 1.0)   # P gain on yaw error -> wz, 0 = off
        self.declare_parameter("start_after", 1.0)    # sim seconds at zero command before walking
        self.declare_parameter("trigger", "state")    # "state" or "timer"
        self.declare_parameter("stats_file", "")
        self.declare_parameter("vel_delay", 0)        # control steps of delay on the joint-velocity obs (1 = duck_walk policy)
        self.declare_parameter("kick_left_policy", "")
        self.declare_parameter("kick_right_policy", "")
        self.declare_parameter("fine_policy", "")      # optional slot "fine" (a second walk policy for line_up before a kick)
        self.declare_parameter("kick_ramp", 0.0)       # s: fade from the walk's last pose into the kick's actions
        self.declare_parameter("mirror_left", True)    # no kick_left file: run kick_right mirrored
        self.declare_parameter("cmd_timeout", 0.5)    # s (sim): no /cmd_vel for this long -> zero command
        p = lambda n: self.get_parameter(n).value  # noqa: E731
        self.cmd = (p("vx"), p("vy"), p("wz"))
        self.k_heading, self.start_after = p("heading_hold"), p("start_after")
        self.stats_file = p("stats_file")
        self.vel_delay = int(p("vel_delay"))
        self.dq_hist = []

        self.sessions = {"walk": ort.InferenceSession(p("policy"), providers=["CPUExecutionProvider"])}
        pdir = os.path.dirname(os.path.abspath(p("policy")))
        for slot in ("kick_right", "kick_left"):
            f = p(slot + "_policy") or os.path.join(pdir, f"{slot}.onnx")
            if os.path.exists(f):
                self.sessions[slot] = ort.InferenceSession(f, providers=["CPUExecutionProvider"])
        self.mirrored = set()
        if "kick_left" not in self.sessions and "kick_right" in self.sessions and p("mirror_left"):
            self.sessions["kick_left"] = self.sessions["kick_right"]
            self.mirrored.add("kick_left")
        if p("fine_policy"):
            self.sessions["fine"] = ort.InferenceSession(p("fine_policy"), providers=["CPUExecutionProvider"])
        self.slot = "walk"
        self.twist, self.twist_t = None, None
        self.cmd_timeout = p("cmd_timeout")
        self.last_action = np.zeros(14, np.float32)
        self.kick_ramp_steps = int(round(float(p("kick_ramp")) / 0.02))
        self.blend_from, self.kick_k = np.zeros(14, np.float32), 0
        self.idx = None            # joint_states index for each policy joint
        self.js = None
        self.imu = None
        self.t0 = None
        self.last_used_stamp = None
        self.steps = []            # (obs sim time, compute ms)

        qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE, history=HistoryPolicy.KEEP_LAST)
        self.pub = self.create_publisher(JointState, "joint_command", qos)
        self.create_subscription(Imu, "imu", self.on_imu, qos)
        self.create_subscription(JointState, "joint_states", self.on_js, qos)
        self.create_subscription(Twist, "cmd_vel", self.on_twist, 10)
        self.create_subscription(String, "policy_select", self.on_select, 10)
        if p("trigger") == "timer":
            self.create_timer(0.02, self.step)   # on the sim clock when use_sim_time is true
            self.on_state = lambda: None
        else:
            self.on_state = self.step
        self.get_logger().info(f"policy={p('policy')} slots={sorted(self.sessions)} cmd={self.cmd} heading_hold={self.k_heading} "
                               f"trigger={p('trigger')} vel_delay={self.vel_delay} mirrored={sorted(self.mirrored)}")

    def on_twist(self, msg):
        self.twist = (msg.linear.x, msg.linear.y, msg.angular.z)
        self.twist_t = self.get_clock().now().nanoseconds * 1e-9

    def on_select(self, msg):
        if msg.data in self.sessions and msg.data != self.slot:
            self.get_logger().info(f"policy slot {self.slot} -> {msg.data}")
            self.slot = msg.data
            if msg.data.startswith("kick"):
                # The kick was trained from episode resets: last action zero and no velocity history. Carrying
                # the walk's last action into it makes it hold still instead of kicking.
                self.blend_from = self.last_action.copy()
                self.kick_k = 0
                self.last_action = np.zeros(14, np.float32)
                self.dq_hist = []

    def on_imu(self, msg):
        self.imu = msg

    def on_js(self, msg):
        if self.idx is None:
            self.idx = [list(msg.name).index(n) for n in POLICY_JOINTS]
        self.js = msg
        self.on_state()

    def step(self):
        if self.js is None or self.imu is None:
            return
        stamp = self.js.header.stamp
        if stamp == self.last_used_stamp:
            return  # one policy step per joint_states sample (uses the latest IMU)
        self.last_used_stamp = stamp
        t_wall = time.perf_counter()
        t = stamp.sec + stamp.nanosec * 1e-9
        if self.t0 is None:
            self.t0 = t
        o = self.imu.orientation
        rot = quat_to_rot(o.w, o.x, o.y, o.z)
        gravity_b = rot.T @ np.array([0.0, 0.0, -1.0])
        av = self.imu.angular_velocity
        gyro = np.array([av.x, av.y, av.z])
        q = np.array(self.js.position, np.float32)[self.idx]
        dq = np.array(self.js.velocity, np.float32)[self.idx]
        cmd = np.zeros(13, np.float32)
        if self.twist is not None:          # driven by a behavior node (ball_game)
            fresh = t - self.twist_t <= self.cmd_timeout
            cmd[0:3] = self.twist if (fresh and self.slot in ("walk", "fine")) else (0.0, 0.0, 0.0)
        elif t - self.t0 >= self.start_after:
            vx, vy, wz = self.cmd
            if self.k_heading > 0:
                yaw = math.atan2(rot[1, 0], rot[0, 0])
                wz = float(np.clip(-self.k_heading * yaw, -0.5, 0.5))
            cmd[0:3] = [vx, vy, wz]
        self.dq_hist = (self.dq_hist + [dq])[-(self.vel_delay + 1):]
        k = self.vel_delay
        dq_obs = self.dq_hist[-1 - k] if len(self.dq_hist) > k else np.zeros(14, np.float32)
        obs = np.concatenate([gyro, gravity_b, q - DEFAULT_POS, dq_obs, self.last_action, cmd]).astype(np.float32)
        sess = self.sessions[self.slot]
        if self.slot in self.mirrored:
            obs = mirror_obs(obs)
        action = sess.run(None, {sess.get_inputs()[0].name: obs[None]})[0][0].astype(np.float32)
        if self.slot in self.mirrored:
            action = mirror_joints(action)
        self.last_action = action
        ramp = self.kick_ramp_steps
        if ramp > 0 and self.slot.startswith("kick") and self.kick_k < ramp:
            self.kick_k += 1
            a = self.kick_k / ramp
            action = a * action + (1.0 - a) * self.blend_from
        out = JointState()
        out.header.stamp = stamp
        out.name = POLICY_JOINTS
        out.position = (DEFAULT_POS + action).astype(float).tolist()
        self.pub.publish(out)
        self.steps.append((t, (time.perf_counter() - t_wall) * 1e3))

    def write_stats(self):
        if not self.stats_file or not self.steps:
            return
        ts = np.array([s[0] for s in self.steps])
        ms = np.array([s[1] for s in self.steps])
        dt = np.diff(ts)
        stats = {"steps": len(ts), "sim_span_s": float(ts[-1] - ts[0]),
                 "rate_hz_sim": float((len(ts) - 1) / (ts[-1] - ts[0])) if len(ts) > 1 else 0.0,
                 "dt_ms_min": float(dt.min() * 1e3) if len(dt) else None,
                 "dt_ms_max": float(dt.max() * 1e3) if len(dt) else None,
                 "missed_ticks": int(np.sum(np.round(dt / 0.02) - 1)) if len(dt) else None,
                 "compute_ms_mean": float(ms.mean()), "compute_ms_p99": float(np.percentile(ms, 99))}
        with open(self.stats_file, "w") as f:
            json.dump(stats, f, indent=1)
        self.get_logger().info("STATS " + json.dumps(stats))


def main():
    rclpy.init()
    node = MicroduckRunner()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        node.write_stats()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
