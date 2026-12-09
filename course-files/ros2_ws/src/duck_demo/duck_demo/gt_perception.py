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

"""gt_perception: the ground-truth stand-in for the perception node (perception:=gt).

Same outputs as SDG's detector node, from the simulator's truth instead of the camera:
  in   /sim/ball, /sim/person   geometry_msgs/PointStamped in odom (sim_demo.py, every tick)
       /tf                      odom -> base_footprint
  out  /ball_estimate, /person_estimate   geometry_msgs/PointStamped in base_footprint, z = 0, at `rate` Hz

`fov_deg` > 0 makes it camera-like: publish only what lies inside that horizontal angle in front of the duck and
within max_range (default 0 = see everything).
"""
import math
import sys

import numpy as np
import rclpy
import rclpy.executors
from geometry_msgs.msg import PointStamped
from rclpy.node import Node
from rclpy.time import Time
from tf2_ros import Buffer, TransformListener


class GtPerception(Node):
    def __init__(self):
        super().__init__("perception")
        for k, v in {"rate": 10.0, "fov_deg": 0.0, "max_range": 6.0, "odom_frame": "odom",
                     "base_frame": "base_footprint"}.items():
            self.declare_parameter(k, v)
        g = lambda n: self.get_parameter(n).value  # noqa: E731
        self.fov, self.max_range, self.odom, self.base = g("fov_deg"), g("max_range"), g("odom_frame"), g("base_frame")
        self.tf = Buffer()
        self.tfl = TransformListener(self.tf, self)
        self.truth = {}
        self.create_subscription(PointStamped, "/sim/ball", lambda m: self.truth.__setitem__("ball", m), 10)
        self.create_subscription(PointStamped, "/sim/person", lambda m: self.truth.__setitem__("person", m), 10)
        self.pub = {k: self.create_publisher(PointStamped, f"/{k}_estimate", 10) for k in ("ball", "person")}
        self.create_timer(1.0 / g("rate"), self.tick)
        self.get_logger().info(f"gt perception at {g('rate')} Hz, fov {self.fov or 'all'}")

    def tick(self):
        for name, m in list(self.truth.items()):
            try:
                tr = self.tf.lookup_transform(self.base, self.odom, Time.from_msg(m.header.stamp))
            except Exception:
                continue
            q, p = tr.transform.rotation, tr.transform.translation
            yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
            c, s = math.cos(yaw), math.sin(yaw)
            x = c * m.point.x - s * m.point.y + p.x
            y = s * m.point.x + c * m.point.y + p.y
            if self.fov > 0 and (x <= 0 or abs(math.degrees(math.atan2(y, x))) > self.fov / 2):
                continue
            if np.hypot(x, y) > self.max_range:
                continue
            out = PointStamped()
            out.header.stamp, out.header.frame_id = m.header.stamp, self.base
            out.point.x, out.point.y = float(x), float(y)
            self.pub[name].publish(out)


def main():
    rclpy.init(args=sys.argv)
    n = GtPerception()
    try:
        rclpy.spin(n)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        n.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
