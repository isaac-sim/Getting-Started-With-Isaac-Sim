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

"""delivery_check: test tool (not a robot node). Scores the game from the simulator's truth, and checks perception.

  in   /sim/ball, /sim/person   truth in odom (sim_demo.py)        /imu   fall check (projected gravity z > -0.5)
       /ball_game/state         the game's own view (logged)       /ball_estimate, /person_estimate  (live check)
       /tf                      odom -> base_footprint
  out  /delivery_check/result   std_msgs/String JSON, once: sim_demo.py stops 2 s later

Success = the real ball at rest (< 0.02 m/s for `rest_s`) within `success_r` (0.5 m) of the person's feet.
Failure = the duck fell, the game gave up, or `timeout` sim seconds passed.

Live perception check (SDG README "live check"): every /ball_estimate and /person_estimate is moved to odom with TF
at its stamp and compared with the truth at that stamp. Error is reported by range band.
Writes `out` (JSON) if given.
"""
import json
import time
import math
import sys

import numpy as np
import rclpy
import rclpy.executors
from geometry_msgs.msg import PointStamped
from rclpy.node import Node
from rclpy.time import Time
from sensor_msgs.msg import Imu
from std_msgs.msg import String
from tf2_ros import Buffer, TransformListener


class DeliveryCheck(Node):
    def __init__(self):
        super().__init__("delivery_check")
        for k, v in {"success_r": 0.5, "rest_v": 0.02, "rest_s": 1.0, "timeout": 140.0, "out": "",
                     "start_after": 2.0, "check_s": 0.0}.items():
            self.declare_parameter(k, v)
        g = lambda n: self.get_parameter(n).value  # noqa: E731
        self.P = {k: g(k) for k in ("success_r", "rest_v", "rest_s", "timeout", "out", "start_after", "check_s")}
        self.tf = Buffer(cache_time=rclpy.duration.Duration(seconds=30))
        self.tfl = TransformListener(self.tf, self)
        self.ball_hist = {}           # stamp ns -> truth xy
        self.person = None
        self.ball, self.ball_v, self.rest = None, 0.0, 0.0
        self.t0, self.t_last, self.done = None, None, False
        self.fell_at, self.game = None, {}
        self.est = {"ball": [], "person": []}
        self.create_subscription(PointStamped, "/sim/ball", self.on_ball, 50)
        self.create_subscription(PointStamped, "/sim/person", self.on_person, 10)
        self.create_subscription(Imu, "/imu", self.on_imu, 10)
        self.timeline = []          # the game's state every 0.5 s (sim), saved with the result
        self.create_subscription(String, "/ball_game/state", self.on_game, 10)
        for k in ("ball", "person"):
            self.create_subscription(PointStamped, f"/{k}_estimate", lambda m, k=k: self.on_est(k, m), 20)
        self.pub = self.create_publisher(String, "/delivery_check/result", 10)

    def on_game(self, m):
        g = json.loads(m.data)
        self.game.update(g)
        if not self.timeline or g["t"] - self.timeline[-1]["t"] >= 0.5:
            self.timeline.append({k: v for k, v in g.items() if k != "stage_time"})

    def on_person(self, m):
        self.person = np.array([m.point.x, m.point.y])

    def on_imu(self, m):
        q = m.orientation
        gz = -(1 - 2 * (q.x * q.x + q.y * q.y))       # projected gravity z in the body frame
        t = Time.from_msg(m.header.stamp).nanoseconds * 1e-9
        if self.fell_at is None and self.t0 is not None and gz > -0.5:
            self.fell_at = round(t - self.t0, 2)

    def on_ball(self, m):
        t = Time.from_msg(m.header.stamp).nanoseconds * 1e-9
        p = np.array([m.point.x, m.point.y])
        if self.t0 is None:
            self.t0 = t
        if self.ball is not None and t > self.t_last:
            v = np.linalg.norm(p - self.ball) / (t - self.t_last)
            self.ball_v = 0.8 * self.ball_v + 0.2 * v
        self.ball, self.t_last = p, t
        ns = Time.from_msg(m.header.stamp).nanoseconds
        self.ball_hist[ns] = p
        if len(self.ball_hist) > 3000:
            for k in sorted(self.ball_hist)[:1000]:
                del self.ball_hist[k]
        self.evaluate(t - self.t0)

    def on_est(self, kind, m):
        try:
            tr = self.tf.lookup_transform("odom", m.header.frame_id, Time.from_msg(m.header.stamp))
        except Exception:
            return
        q, p = tr.transform.rotation, tr.transform.translation
        yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        c, s = math.cos(yaw), math.sin(yaw)
        e = np.array([c * m.point.x - s * m.point.y + p.x, s * m.point.x + c * m.point.y + p.y])
        truth = self.ball_hist.get(Time.from_msg(m.header.stamp).nanoseconds) if kind == "ball" else self.person
        if truth is None:
            return
        t = Time.from_msg(m.header.stamp).nanoseconds * 1e-9 - (self.t0 or 0.0)
        ray = truth - np.array([p.x, p.y])           # camera -> truth, on the floor
        ray = ray / max(float(np.linalg.norm(ray)), 1e-6)
        self.est[kind].append({"t": round(t, 2), "range": round(float(np.linalg.norm(truth - np.array([p.x, p.y]))), 3),
                               "err": round(float(np.linalg.norm(e - truth)), 3),
                               "along": round(float(np.dot(e - truth, ray)), 3)})   # + = estimate beyond the truth

    def evaluate(self, ts):
        if self.done or self.person is None or ts < self.P["start_after"]:
            return
        dist = float(np.linalg.norm(self.ball - self.person))
        self.rest = self.rest + 0.02 if (self.ball_v < self.P["rest_v"] and dist <= self.P["success_r"]) else 0.0
        reason = None
        if self.rest >= self.P["rest_s"]:
            reason = "delivered"
        elif self.fell_at is not None:
            reason = "fell"
        elif self.game.get("state") == "gave_up":
            reason = "gave_up"
        elif ts >= self.P["timeout"]:
            reason = "timeout"
        elif self.P["check_s"] > 0 and ts >= self.P["check_s"]:
            reason = "check_only"
        if reason:
            self.finish(reason, ts, dist)

    def summary(self, kind):
        L = self.est[kind]
        if not L:
            return {"n": 0}
        err = np.array([x["err"] for x in L])
        rng = np.array([x["range"] for x in L])
        out = {"n": len(L), "err_median_m": round(float(np.median(err)), 3), "err_p90_m": round(float(np.percentile(err, 90)), 3),
               "along_ray_median_m": round(float(np.median([x.get("along", 0.0) for x in L])), 3)}
        for lo, hi in ((0.0, 1.0), (1.0, 2.0), (2.0, 9.0)):
            m = (rng >= lo) & (rng < hi)
            if m.any():
                out[f"{lo:g}-{hi:g}m"] = {"n": int(m.sum()), "err_median_m": round(float(np.median(err[m])), 3),
                                         "rel_err_median": round(float(np.median(err[m] / np.maximum(rng[m], 0.05))), 3)}
        return out

    def finish(self, reason, ts, dist):
        self.done = True
        r = {"success": reason == "delivered", "reason": reason, "sim_s": round(ts, 2), "fell_at": self.fell_at,
             "ball_to_person_m": round(dist, 3), "ball": [round(float(v), 3) for v in self.ball],
             "game": {k: self.game.get(k) for k in ("state", "kicks", "search_s", "stage_time")},
             "live_check": {"ball": self.summary("ball"), "person": self.summary("person")}}
        self.get_logger().info("RESULT " + json.dumps(r))
        if self.P["out"]:
            with open(self.P["out"], "w") as f:
                json.dump({**r, "timeline": self.timeline, "estimates": self.est}, f, indent=1)
        for _ in range(3):
            self.pub.publish(String(data=json.dumps(r)))


def main():
    rclpy.init(args=sys.argv)
    n = DeliveryCheck()
    try:   # exit 2 s (wall) after the result, so the launch ends and a seed loop can move on
        done_at = None
        while rclpy.ok():
            rclpy.spin_once(n, timeout_sec=0.1)
            if n.done and done_at is None:
                done_at = time.monotonic()
            if done_at is not None and time.monotonic() - done_at > 2.0:
                break
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        n.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
