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

"""Offline check of the perception node's math on rendered frames with ground truth (no sim, no ROS).

For each frame in a gen_dataset.py --meta folder:
  1. run the detector (same Detector class and threshold as the node),
  2. build base_footprint from the true camera pose (origin = camera projected to z = 0, x = camera
     heading), and the optical-frame pose R, t of the camera in it,
  3. ray-cast each matched box (IoU >= 0.5 with ground truth) and compare with the true floor point.

Ball truth: the ball center dropped to the floor (spheres exact; SimReady balls approximate, flagged).
Person truth: the character's root (between the feet).

Also runs the same ray cast on the *ground-truth* boxes, which separates geometry error from
detector box error, and repeats it with a pitch error injected into the camera pose (the head
nods while walking; the node uses TF, so this is what a TF/pitch mismatch of that size costs).

Usage (any venv with the package installed, see lesson 07; no ROS needed):
  offline_check --data DIR [--model duck|randomized_lighting|fixed_lighting|PATH] [--backend onnxruntime|tensorrt]
      [--scale 0.5] [--camera-height-offset 0.05] [--out results.json] [--limit N]

--camera-height-offset adds that many meters to the camera height the estimate uses (the frames and the
truth stay the same): lesson 07's "tell the estimator the camera is 5 cm higher" break, offline.
Rows in --out keep the ground-truth and detector boxes (gt_box, det_box) for the 07 challenge script.
"""
import argparse
import json
import math
import os

import numpy as np

from duck_perception.detector import CLASSES, Detector, resolve_model
from duck_perception.geometry import estimate_ball, estimate_floor_point, push_along_ray


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - ix * iy
    return ix * iy / u if u > 0 else 0.0


def rot_x(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def camera_in_base(meta):
    """USD camera-to-world (row-vector convention) -> base_footprint, optical R, t, and world->base."""
    M = np.array(meta["cam_to_world_usd"])        # p_world_row = p_cam_row @ M
    Rw_usdcam = M[:3, :3].T                        # column convention: p_w = R @ p_c + t
    t_w = M[3, :3]
    # USD camera: x right, y up, looks down -z. ROS optical: x right, y down, z forward.
    usd_from_opt = np.diag([1.0, -1.0, -1.0])
    Rw_opt = Rw_usdcam @ usd_from_opt
    fwd = Rw_opt[:, 2]
    yaw = math.atan2(fwd[1], fwd[0])
    Rw_base = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]])
    o = np.array([t_w[0], t_w[1], 0.0])
    R = Rw_base.T @ Rw_opt
    t = Rw_base.T @ (t_w - o)
    to_base = lambda p: Rw_base.T @ (np.asarray(p, float) - o)  # noqa: E731
    return R, t, to_base


def static_pose(h, pitch, roll):
    """Optical-frame pose in base_footprint for a camera at height h, pitch (deg, - = down), roll (deg)."""
    # base axes of the optical frame for a level camera looking along +x: z_opt = +x, x_opt = -y, y_opt = -z
    R0 = np.array([[0, 0, 1], [-1, 0, 0], [0, -1, 0]], float)
    cp, sp = math.cos(math.radians(-pitch)), math.sin(math.radians(-pitch))
    Ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])          # pitch down about base y
    return Ry @ R0 @ rot_x(0) @ np.array([[math.cos(math.radians(roll)), -math.sin(math.radians(roll)), 0],
                                           [math.sin(math.radians(roll)), math.cos(math.radians(roll)), 0], [0, 0, 1]]), np.array([0, 0, h])


def est_static(name, mode, box, K, R, t, r, img_h, person_offset):
    if name == "ball" and mode in ("centre", "clip"):
        return estimate_ball(box, K, R, t, r, img_h=img_h if mode == "clip" else None)
    p = estimate_floor_point(box, K, R, t)
    if p is not None and mode == "feetoff":
        p = push_along_ray(p, t, person_offset)
    return p


def K_from(meta):
    W, H = meta["W"], meta["H"]
    fx = (W / 2) / math.tan(math.radians(meta["hfov_deg"] / 2))
    return (fx, fx, W / 2, H / 2)   # square pixels, principal point at the center (USD camera, no offset)


def project(p_base, K, R, t):
    pc = R.T @ (p_base - t)
    return K[0] * pc[0] / pc[2] + K[2], K[1] * pc[1] / pc[2] + K[3], pc[2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--model", default="duck", help="duck | randomized_lighting | fixed_lighting or a path to an .onnx")
    ap.add_argument("--backend", default="onnxruntime")
    ap.add_argument("--camera-height-offset", type=float, default=0.0, help="m added to the camera height for the estimate")
    ap.add_argument("--thr", type=float, default=0.5)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--pitch-errors", default="1,2,5", help="deg of pitch error to inject (geometry-only rows)")
    ap.add_argument("--static-pose", default="0.2407,-6.01,2.22",
                    help="h,pitch,roll of a fixed camera pose (velstand walk mean, head_pose_walk.py): the 'static TF' rows "
                         "use it instead of the true pose, i.e. what the estimate costs if the head's nod is ignored")
    ap.add_argument("--person-offset", type=float, default=0.11, help="m added along the ray for 'feetoff' rows")
    ap.add_argument("--scale", type=float, default=1.0, help="downscale frames (0.5 = 640x360, SIL's live topic)")
    ap.add_argument("--node-radius", type=float, default=0.06, help="ball radius the node assumes (m)")
    ap.add_argument("--out", default="")
    a = ap.parse_args()

    import cv2
    coco = json.load(open(os.path.join(a.data, "annotations.json")))
    gt = {}
    for g in coco["annotations"]:
        x, y, w, h = (v * a.scale for v in g["bbox"])
        gt.setdefault(g["image_id"], []).append((g["category_id"] - 1, (x, y, x + w, y + h)))
    metas = [json.loads(l) for l in open(os.path.join(a.data, "meta.jsonl"))]
    if a.limit:
        metas = metas[:a.limit]
    det = Detector(resolve_model(a.model), a.backend)
    perr = [float(v) for v in a.pitch_errors.split(",") if v]
    rows, timings = [], []
    for k, m in enumerate(metas):
        rgb = cv2.imread(os.path.join(a.data, "images", m["file_name"]))[..., ::-1].copy()
        if a.scale != 1.0:
            rgb = cv2.resize(rgb, None, fx=a.scale, fy=a.scale, interpolation=cv2.INTER_AREA)
            m = dict(m, W=rgb.shape[1], H=rgb.shape[0])
        dets, tm = det(rgb, a.thr)
        if k >= 5:                                   # skip warm-up frames
            timings.append(tm)
        K = K_from(m)
        R, t, to_base = camera_in_base(m)
        truths = [("ball", to_base([b["c"][0], b["c"][1], 0.0]), b["r"], b["exact"], to_base(b["c"])) for b in m["balls"]]
        truths += [("person", to_base(p["feet"]), None, True, None) for p in m["people"]]
        g_boxes = gt.get(m["image_id"], [])
        for name, p_true, r, exact, centre in truths:
            ci = CLASSES.index(name)
            # match the GT box: the GT box of this class whose ray-cast lands nearest the truth
            cand = [b for c, b in g_boxes if c == ci]
            if name == "ball":
                u, v, _ = project(centre, K, R, t)
                cand = [b for b in cand if b[0] - 2 <= u <= b[2] + 2 and b[1] - 2 <= v <= b[3] + 2]
            if not cand:
                continue
            gbox = min(cand, key=lambda b: abs(0.5 * (b[0] + b[2]) - project(p_true if name == "person" else centre, K, R, t)[0]))
            dbox = max(((s, b) for c, s, b in dets if c == ci and iou(b, gbox) >= 0.5), default=None)
            row = {"frame": m["image_id"], "cls": name, "range_true": float(np.hypot(*p_true[:2])), "exact": exact,
                   "cam_h": float(t[2]), "box_h": gbox[3] - gbox[1], "detected": dbox is not None}

            Himg = m["H"]
            row["gt_box"] = [round(float(v), 1) for v in gbox]
            row["det_box"] = [round(float(v), 1) for v in dbox[1]] if dbox else None
            row["truth_xy"] = [round(float(v), 4) for v in p_true[:2]]
            te = t + np.array([0.0, 0.0, a.camera_height_offset])   # the camera height the estimator is told

            def est(box, Rx, mode):
                if name == "ball" and mode == "centre":
                    return estimate_ball(box, K, Rx, te, r)
                if name == "ball" and mode == "clip":
                    return estimate_ball(box, K, Rx, te, r, img_h=Himg)
                p = estimate_floor_point(box, K, Rx, te)
                if p is not None and mode == "feetoff":
                    p = push_along_ray(p, te, a.person_offset)
                return p

            row["clipped"] = bool(gbox[3] >= Himg - 3)
            modes = ["centre", "clip", "bottom"] if name == "ball" else ["feet", "feetoff"]
            sh, sp, sr = (float(v) for v in a.static_pose.split(","))
            Rs, ts = static_pose(sh, sp, sr)
            if name == "ball":
                row["diam_mm"] = round(2000 * r)
            if name == "ball":   # the node's fixed radius (120 mm ball) on balls of other sizes
                pr = estimate_ball(dbox[1] if dbox else gbox, K, R, te, a.node_radius, img_h=Himg)
                if pr is not None:
                    row["r_fixed_centre_range_err"] = float(np.hypot(*pr[:2]) - row["range_true"])
                    row["diam_mm"] = round(2000 * r)
            for mode in modes:
                ps = est_static(name, mode, gbox, K, Rs, ts, r, Himg, a.person_offset)
                if ps is not None:
                    row[f"static_{mode}_range_err"] = float(np.hypot(*ps[:2]) - row["range_true"])
                for src, box in (("gt", gbox), ("det", dbox[1] if dbox else None)):
                    if box is None:
                        continue
                    p = est(box, R, mode)
                    if p is not None:
                        row[f"{src}_{mode}_range_err"] = float(np.hypot(*p[:2]) - row["range_true"])
                        row[f"{src}_{mode}_pos_err"] = float(np.hypot(*(p[:2] - p_true[:2])))
                for d in perr:      # camera pitched d deg further down than TF says (rotate about optical x)
                    p = est(gbox, R @ rot_x(d), mode)
                    if p is not None:
                        row[f"pitch{d:+g}_{mode}_range_err"] = float(np.hypot(*p[:2]) - row["range_true"])
            rows.append(row)
        if k % 100 == 0:
            print(f"[offline] {k}/{len(metas)}", flush=True)

    summary = summarise(rows, timings, det.backend, metas[0]["W"], metas[0]["H"])
    print(json.dumps(summary, indent=1))
    if a.out:
        json.dump({"summary": summary, "rows": rows}, open(a.out, "w"))


def summarise(rows, timings, backend, W, H):
    bins = [(0.3, 0.5), (0.5, 1.0), (1.0, 1.5), (1.5, 2.0), (2.0, 3.0)]
    out = {"backend": backend, "input": f"{W}x{H}", "n_rows": len(rows)}
    if timings:
        for k in ("pre", "infer", "post", "total"):
            v = [t[k] for t in timings]
            out[f"latency_{k}_ms"] = {"p50": round(float(np.percentile(v, 50)), 2), "p99": round(float(np.percentile(v, 99)), 2), "n": len(v)}

    def table(cls, key, exact_only=False):
        tab = []
        for lo, hi in bins:
            rs = [r for r in rows if r["cls"] == cls and lo <= r["range_true"] < hi and key in r and (r["exact"] or not exact_only)]
            if not rs:
                tab.append({"bin": f"{lo}-{hi}", "n": 0})
                continue
            e = np.array([r[key] for r in rs])
            tab.append({"bin": f"{lo}-{hi}", "n": len(rs), "median": round(float(np.median(e)), 3),
                        "mae": round(float(np.mean(np.abs(e))), 3), "p90_abs": round(float(np.percentile(np.abs(e), 90)), 3),
                        "rel_mae_pct": round(float(np.mean(np.abs(e) / np.array([r["range_true"] for r in rs]))) * 100, 1)})
        return tab

    keys = sorted({k for r in rows for k in r if k.endswith("_err")})
    for cls in ("ball", "person"):
        n = [r for r in rows if r["cls"] == cls and 0.3 <= r["range_true"] < 3.0]
        out[f"{cls}_n_in_0.3-3m"] = len(n)
        out[f"{cls}_recall_in_0.3-3m"] = round(sum(r["detected"] for r in n) / max(1, len(n)), 3)
        for k in keys:
            if any(k in r for r in rows if r["cls"] == cls):
                out[f"{cls}:{k}"] = table(cls, k, exact_only=(cls == "ball"))
    return out


if __name__ == "__main__":
    main()
