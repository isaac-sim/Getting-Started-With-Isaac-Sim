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

"""Test tool: replay gen_dataset.py --meta frames as a fake head camera (no Isaac Sim).

Publishes, on its own simulated /clock at 10 Hz:
  /duck/head_camera/image_raw (rgb8), /duck/head_camera/camera_info  frame head_camera_optical
  /tf  base_footprint -> head_camera_optical for each frame (true camera pose)
  /gt/ball_estimate, /gt/person_estimate  the true floor points (same frame/stamp as perception)
and records what perception publishes on /ball_estimate, /person_estimate, matched by stamp,
into --out (JSON). Checks the ROS wiring and end-to-end latency, not accuracy (offline_check.py).
"""
import argparse
import json
import math
import os
import time

import cv2
import numpy as np
import rclpy
from geometry_msgs.msg import PointStamped, TransformStamped
from rclpy.node import Node
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import CameraInfo, Image
from tf2_ros import TransformBroadcaster

from duck_perception.tools.offline_check import K_from, camera_in_base


def R_to_quat(R):
    w = math.sqrt(max(0.0, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2
    x = math.copysign(math.sqrt(max(0.0, 1 + R[0, 0] - R[1, 1] - R[2, 2])) / 2, R[2, 1] - R[1, 2])
    y = math.copysign(math.sqrt(max(0.0, 1 - R[0, 0] + R[1, 1] - R[2, 2])) / 2, R[0, 2] - R[2, 0])
    z = math.copysign(math.sqrt(max(0.0, 1 - R[0, 0] - R[1, 1] + R[2, 2])) / 2, R[1, 0] - R[0, 1])
    return x, y, z, w


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--rate", type=float, default=10.0)
    ap.add_argument("--out", required=True)
    a, _ = ap.parse_known_args()
    metas = [json.loads(l) for l in open(os.path.join(a.data, "meta.jsonl"))][:a.n]

    rclpy.init()
    n = Node("frame_replay")
    p_clock = n.create_publisher(Clock, "/clock", 10)
    p_img = n.create_publisher(Image, "/duck/head_camera/image_raw", 10)
    p_info = n.create_publisher(CameraInfo, "/duck/head_camera/camera_info", 10)
    _p_gt = {k: n.create_publisher(PointStamped, f"/gt/{k}_estimate", 10) for k in ("ball", "person")}
    tfb = TransformBroadcaster(n)
    got, sent = [], {}

    def on_est(kind):
        def cb(m):
            key = (m.header.stamp.sec, m.header.stamp.nanosec)
            got.append({"kind": kind, "stamp": key, "x": m.point.x, "y": m.point.y, "frame": m.header.frame_id,
                        "latency_ms": 1e3 * (time.perf_counter() - sent.get(key, (None, float("nan")))[1])})
        return cb
    n.create_subscription(PointStamped, "/ball_estimate", on_est("ball"), 10)
    n.create_subscription(PointStamped, "/person_estimate", on_est("person"), 10)

    # wait for the perception node to subscribe
    t_end = time.time() + 120
    while p_img.get_subscription_count() == 0 and time.time() < t_end:
        rclpy.spin_once(n, timeout_sec=0.2)
    time.sleep(2.0)
    truth = []
    for i, m in enumerate(metas):
        sim_t = 1.0 + i / a.rate
        st = rclpy.time.Time(seconds=sim_t).to_msg()
        p_clock.publish(Clock(clock=st))
        R, t, to_base = camera_in_base(m)
        tr = TransformStamped()
        tr.header.stamp, tr.header.frame_id, tr.child_frame_id = st, "base_footprint", "head_camera_optical"
        tr.transform.translation.x, tr.transform.translation.y, tr.transform.translation.z = map(float, t)
        q = R_to_quat(R)
        tr.transform.rotation.x, tr.transform.rotation.y, tr.transform.rotation.z, tr.transform.rotation.w = q
        tfb.sendTransform(tr)
        fx, fy, cx, cy = K_from(m)
        info = CameraInfo(width=m["W"], height=m["H"], distortion_model="plumb_bob", d=[0.0] * 5,
                          k=[fx, 0.0, cx, 0.0, fy, cy, 0.0, 0.0, 1.0],
                          p=[fx, 0.0, cx, 0.0, 0.0, fy, cy, 0.0, 0.0, 0.0, 1.0, 0.0],
                          r=[1.0, 0, 0, 0, 1.0, 0, 0, 0, 1.0])
        info.header.stamp, info.header.frame_id = st, "head_camera_optical"
        p_info.publish(info)
        rgb = cv2.imread(os.path.join(a.data, "images", m["file_name"]))[..., ::-1].copy()
        img = Image(height=rgb.shape[0], width=rgb.shape[1], encoding="rgb8", step=rgb.shape[1] * 3, data=rgb.tobytes())
        img.header.stamp, img.header.frame_id = st, "head_camera_optical"
        sent[(st.sec, st.nanosec)] = (i, time.perf_counter())
        p_img.publish(img)
        for b in m["balls"]:
            pb = to_base([b["c"][0], b["c"][1], 0.0]); truth.append({"kind": "ball", "frame_i": i, "x": pb[0], "y": pb[1], "exact": b["exact"]})
        for pp in m["people"]:
            pb = to_base(pp["feet"]); truth.append({"kind": "person", "frame_i": i, "x": pb[0], "y": pb[1], "exact": True})
        t_next = time.time() + 1.0 / a.rate
        while time.time() < t_next:
            rclpy.spin_once(n, timeout_sec=0.01)
    t_end = time.time() + 2
    while time.time() < t_end:
        rclpy.spin_once(n, timeout_sec=0.05)

    idx = {k: v[0] for k, v in sent.items()}
    rows = []
    for g in got:
        i = idx.get(tuple(g["stamp"]))
        cands = [t for t in truth if t["frame_i"] == i and t["kind"] == g["kind"]]
        if i is None or not cands:
            rows.append({**g, "frame_i": i, "err": None}); continue
        best = min(cands, key=lambda t: math.hypot(t["x"] - g["x"], t["y"] - g["y"]))
        rows.append({**g, "frame_i": i, "err": math.hypot(best["x"] - g["x"], best["y"] - g["y"]),
                     "range_true": math.hypot(best["x"], best["y"]), "exact": best["exact"]})
    lat = [r["latency_ms"] for r in rows if not math.isnan(r["latency_ms"])]
    summ = {"frames_sent": len(metas), "estimates": len(rows), "frames_with_estimate": len({r["frame_i"] for r in rows}),
            "frame_ids": sorted({r["frame"] for r in rows}),
            "latency_ms_p50": float(np.percentile(lat, 50)) if lat else None, "latency_ms_p99": float(np.percentile(lat, 99)) if lat else None}
    for k in ("ball", "person"):
        e = [r["err"] for r in rows if r["kind"] == k and r["err"] is not None and r.get("exact")]
        summ[f"{k}_n"] = len(e)
        summ[f"{k}_pos_err_median_m"] = float(np.median(e)) if e else None
    print(json.dumps(summ, indent=1))
    json.dump({"summary": summ, "rows": rows}, open(a.out, "w"))
    n.destroy_node(); rclpy.shutdown()


if __name__ == "__main__":
    main()
