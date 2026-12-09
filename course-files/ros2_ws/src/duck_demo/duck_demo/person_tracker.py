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

"""person_tracker: /person_estimate -> constant-velocity Kalman filter (person_kf.py) -> /person_track.

Plain rclpy, no Isaac Sim; the filter itself is person_kf.PersonKF.

In   /person_estimate  geometry_msgs/PointStamped in base_footprint, only while a person is seen (the
                       detector's perception_node.py, or gt_perception.py; person class only by topic). z = 0, or
                       z > 0 = that estimate's along-ray 1-sigma (m), passed to PersonKF.update(sd_along=)
     /ball_estimate    geometry_msgs/PointStamped: a "person" on top of a ball in the same frame is vetoed
     /tf               odom -> base_footprint (estimates are tracked in odom so the duck's own motion is not
                       mistaken for person motion; the base origin is used as the camera ray origin)
Out  /person_track     std_msgs/String, JSON, at `rate` Hz:
       t        sim time (s)
       valid    true while tracking or coasting (last hit <= lost_s ago); false = lost / never seen
       state    none | tracking | coasting | lost
       age      s since the last accepted estimate (null if never seen)
       frame    "odom";  x, y, vx, vy (m, m/s, odom), speed (m/s), pos_std (m, 1-sigma)
       base_x, base_y, range, bearing   the track in base_footprint now (m, m, rad; bearing 0 = straight ahead)
       stats    extra, diagnostics only (not part of the contract): counts of accepted, gate (jump rejected),
                ball (vetoed), candidate, init, switch, ...

Params (ROS): odom_frame (odom), base_frame (base_footprint), rate (20.0), plus every person_kf.DEFAULTS key
(accel_sd, gate_chi2, max_jump, min_gate, confirm_n, switch_n, coast_s, lost_s, ...).

Run: normally via the launch file below. By hand, in the Isaac ROS container with the course's FastDDS profile set:
    venv/bin/python person_tracker.py --ros-args -p use_sim_time:=true
Launch:  ros2 launch ./duck_demo.launch.py ... tracker:=true [tracker_params:="gate_chi2:=9.21 lost_s:=1.5"]
         (node "person_tracker"; tracker_params = space-separated key:=value pairs, each passed as -p, no quoting)
Tests (offline, no ROS, no Isaac Sim), from this folder:
    python3 -m pytest -q test_person_kf.py
    # host without numpy/pytest:  uv run --with numpy --with pytest python -m pytest -q test_person_kf.py
"""
import json
import math
import sys

import rclpy
import rclpy.executors
from geometry_msgs.msg import PointStamped
from rcl_interfaces.msg import ParameterDescriptor
from rclpy.node import Node
from rclpy.time import Time
from std_msgs.msg import String
from tf2_ros import Buffer, TransformListener

from duck_demo.person_kf import DEFAULTS, PersonKF


def yaw_of(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


class PersonTracker(Node):
    def __init__(self):
        super().__init__("person_tracker")
        own = {"odom_frame": "odom", "base_frame": "base_footprint", "rate": 20.0}
        for k, v in {**own, **DEFAULTS}.items():
            self.declare_parameter(k, v, ParameterDescriptor(dynamic_typing=True))   # lost_s:=2 (int) is fine
        g = {k: self.get_parameter(k).value for k in {**own, **DEFAULTS}}
        self.odom, self.base, rate = g["odom_frame"], g["base_frame"], float(g["rate"])
        self.kf = PersonKF(**{k: type(DEFAULTS[k])(g[k]) for k in DEFAULTS})
        self.tf = Buffer()
        self.tfl = TransformListener(self.tf, self)
        self.create_subscription(PointStamped, "/person_estimate", self.on_est("person"), 10)
        self.create_subscription(PointStamped, "/ball_estimate", self.on_est("ball"), 10)
        self.pub = self.create_publisher(String, "/person_track", 10)
        self.create_timer(1.0 / rate, self.tick)
        self.get_logger().info(f"person_tracker: {self.odom} frame, {rate:.0f} Hz, params {self.kf.p}")

    def pose(self, frame, stamp=None):
        """odom <- frame at stamp (latest if that fails): (x, y, yaw) or None."""
        for t in ([Time.from_msg(stamp)] if stamp is not None else []) + [Time()]:
            try:
                tr = self.tf.lookup_transform(self.odom, frame, t)
                p = tr.transform.translation
                return p.x, p.y, yaw_of(tr.transform.rotation)
            except Exception:
                continue
        return None

    def on_est(self, label):
        def cb(m):
            pose = self.pose(m.header.frame_id, m.header.stamp)
            if pose is None:
                return
            x0, y0, yaw = pose
            c, s = math.cos(yaw), math.sin(yaw)
            xy = (x0 + c * m.point.x - s * m.point.y, y0 + s * m.point.x + c * m.point.y)
            t = Time.from_msg(m.header.stamp).nanoseconds * 1e-9
            if label == "ball":
                self.kf.ball(t, xy)
            else:
                # z > 0: the estimate's own along-ray sd (perception_node person_clip:=anchor, feet below the frame)
                self.kf.update(t, xy, label="person", origin=(x0, y0), sd_along=m.point.z if m.point.z > 0 else None)
        return cb

    def tick(self):
        t = self.get_clock().now().nanoseconds * 1e-9
        st = self.kf.state(t)
        out = {"t": round(t, 3), "frame": self.odom, **st, "speed": None, "base_x": None, "base_y": None,
               "range": None, "bearing": None, "stats": self.kf.stats}
        if st["x"] is not None:
            out["speed"] = math.hypot(st["vx"], st["vy"])
            pose = self.pose(self.base)
            if pose is not None:
                x0, y0, yaw = pose
                dx, dy = st["x"] - x0, st["y"] - y0
                c, s = math.cos(yaw), math.sin(yaw)
                out["base_x"], out["base_y"] = c * dx + s * dy, -s * dx + c * dy
                out["range"], out["bearing"] = math.hypot(dx, dy), math.atan2(out["base_y"], out["base_x"])
        for k, v in out.items():
            if isinstance(v, float):
                out[k] = round(v, 4)
        self.pub.publish(String(data=json.dumps(out)))


def main():
    rclpy.init(args=sys.argv)
    n = PersonTracker()
    try:
        rclpy.spin(n)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        n.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
