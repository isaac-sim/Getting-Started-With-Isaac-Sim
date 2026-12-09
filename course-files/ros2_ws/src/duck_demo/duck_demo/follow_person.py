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

"""follow_person: follow the walking person at 0.7-0.9 m.

The behavior node for `duck_demo.launch.py behavior:=follow` (in place of ball_game). Plain rclpy, no Isaac Sim;
the control law is follow_ctrl.FollowCtrl (offline tests: test_follow_ctrl.py).

In   /person_track     std_msgs/String JSON from person_tracker.py (odom: valid, state, age, x, y, vx, vy, t, ...)
     /person_estimate  geometry_msgs/PointStamped in base_footprint (raw, any person): the too-close rule and the range checks
     /tf               odom -> base_footprint (the duck's pose)
Out  /cmd_vel          geometry_msgs/Twist for policy_runner's walk policy, at 50 Hz (sim time)
     /follow/state     std_msgs/String JSON at 10 Hz:
                         t, state (following | holding | too-close | searching), distance (m, duck -> tracked person,
                         null while searching), bearing (rad, + = left), track (tracker state), age (s),
                         cmd [vx, vy, wz], search_s, too_close_s, duck [x, y, yaw]

Params: every follow_ctrl.DEFAULTS key (see follow_ctrl.py for the values: target_dist, stop_dist, max_vx, lost_s, search_wz,
yaw_remap, ...), plus odom_frame, base_frame, start_after (s at zero command first, 1.0), and out (path: if set,
every /follow/state message is also appended there as one JSON line, set with the launch argument follow_out:=).
"""
import json
import math
import sys

import rclpy
import rclpy.executors
from geometry_msgs.msg import PointStamped, Twist
from rcl_interfaces.msg import ParameterDescriptor
from rclpy.node import Node
from rclpy.time import Time
from std_msgs.msg import String
from tf2_ros import Buffer, TransformListener

from duck_demo.follow_ctrl import DEFAULTS, FollowCtrl

CTRL_DT = 0.02


def yaw_of(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


class FollowPerson(Node):
    def __init__(self):
        super().__init__("follow_person")
        own = {"odom_frame": "odom", "base_frame": "base_footprint", "start_after": 1.0, "out": ""}
        for k, v in {**own, **DEFAULTS}.items():
            self.declare_parameter(k, v, ParameterDescriptor(dynamic_typing=True))
        g = {k: self.get_parameter(k).value for k in {**own, **DEFAULTS}}
        self.odom, self.base, self.start_after = g["odom_frame"], g["base_frame"], float(g["start_after"])
        cp = {}
        for k, d in DEFAULTS.items():
            v = g[k]
            cp[k] = (str(v).lower() == "true") if isinstance(d, bool) else type(d)(v)
        self.ctrl = FollowCtrl(**cp)
        self.keep_s = max(1.0, float(cp.get("bound_window", DEFAULTS["bound_window"])), float(cp.get("near_window", DEFAULTS["near_window"])))
        self.tf = Buffer()
        self.tfl = TransformListener(self.tf, self)
        self.track = None
        self.people = []                     # (stamp, x, y) in odom, raw person estimates
        self.create_subscription(String, "/person_track", self.on_track, 10)
        self.create_subscription(PointStamped, "/person_estimate", self.on_person, 10)
        self.pub_cmd = self.create_publisher(Twist, "/cmd_vel", 10)
        self.pub_state = self.create_publisher(String, "/follow/state", 10)
        self.t0, self.n = None, 0
        self.log = open(g["out"], "w") if g["out"] else None
        self.create_timer(CTRL_DT, self.tick)
        self.get_logger().info(f"follow_person: {self.ctrl.p}")

    def pose(self, frame, stamp=None):
        for t in ([Time.from_msg(stamp)] if stamp is not None else []) + [Time()]:
            try:
                tr = self.tf.lookup_transform(self.odom, frame, t)
                p = tr.transform.translation
                return p.x, p.y, yaw_of(tr.transform.rotation)
            except Exception:
                continue
        return None

    def on_track(self, m):
        self.track = json.loads(m.data)

    def on_person(self, m):
        pose = self.pose(m.header.frame_id, m.header.stamp)
        if pose is None:
            return
        x0, y0, yaw = pose
        c, s = math.cos(yaw), math.sin(yaw)
        t = Time.from_msg(m.header.stamp).nanoseconds * 1e-9
        self.people = [q for q in self.people if t - q[0] <= self.keep_s] + \
            [(t, x0 + c * m.point.x - s * m.point.y, y0 + s * m.point.x + c * m.point.y)]

    def tick(self):
        t = self.get_clock().now().nanoseconds * 1e-9
        duck = self.pose(self.base)
        if duck is None:
            return
        if self.t0 is None:
            self.t0 = t
        if t - self.t0 < self.start_after:
            cmd, info = (0.0, 0.0, 0.0), {"t": round(t, 3), "state": "holding", "distance": None, "settle": True}
        else:
            cmd = self.ctrl.step(t, duck, self.track, self.people)
            info = self.ctrl.info
        m = Twist()
        m.linear.x, m.linear.y, m.angular.z = (float(v) for v in cmd)
        self.pub_cmd.publish(m)
        self.n += 1
        if self.n % 5 == 0:
            out = {**info, "cmd": [round(float(v), 3) for v in cmd],
                   "duck": [round(duck[0], 3), round(duck[1], 3), round(duck[2], 3)]}
            s = json.dumps(out)
            self.pub_state.publish(String(data=s))
            if self.log:
                self.log.write(s + "\n")
                if self.n % 50 == 0:
                    self.log.flush()


def main():
    rclpy.init(args=sys.argv)
    n = FollowPerson()
    try:
        rclpy.spin(n)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        if n.log:
            n.log.close()
        n.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
