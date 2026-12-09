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

"""Lesson 07 challenge, one solution: a person whose feet are cut off by the bottom of the frame.

The node casts a ray through the bottom-center of a person's box and calls that the feet. When the
person is close, the feet drop out of the frame and the box bottom is the image's bottom edge. The ray
through the bottom row passes the person's legs (at the true range) and carries on down to the floor
behind them, so the node reports the person *farther* away than they are. How much farther depends on
how close they are: anyone nearer than the distance where the bottom row meets the floor (about 0.9 m
for the duck's head camera, about a quarter meter up and pitched about 5 degrees down) is reported at that distance.

The fix used here, when the box touches the bottom edge:
  * width rule: a standing person is about W_PERSON = 0.40 m wide in the head camera's view, so
    range ~ W_PERSON * fx / box_width_px, along the ray through the box's center column;
  * edge bound: the feet are out of frame, so the person is nearer than where the bottom row meets the
    floor. Clamp the width-rule range to that distance.
(The head is usually cut off too, at this camera height, so the top of the box doesn't help.)

Measure it (no Isaac Sim; frames with ground truth from render_walking_camera.py, as in offline_check.py):

  person_clipped --data ~/microduck/synthetic-data/datasets/walking_camera --model duck

Clipped people are rare in a dataset (3 of 145 in walking_camera), so the script makes them: for each
whole person the detector finds, it moves the bottom of the image up so the box loses 15, 30, 45 or 60 %
of its height (the camera matrix doesn't change, only rows below the cut are gone) and clips the box
there. Then it compares three answers with the true feet position:
  node      the node's rule (box bottom + 0.11 m), what perception_node.py publishes today
  fixed     this file's estimate_person()
  (and at cut 0, the unclipped baseline for both)
"""
import argparse
import json
import os

import numpy as np

from duck_perception.geometry import estimate_floor_point, push_along_ray

W_PERSON = 0.40     # m, typical width of a standing person in the head camera's view (GT p10-p90 0.14-0.40 in walking_camera)
EDGE_PX = 2


def node_rule(box, K, R, t, offset=0.11):
    """What perception_node.py does for every person box."""
    p = estimate_floor_point(box, K, R, t)
    return None if p is None else push_along_ray(p, t, offset)


def estimate_person(box, K, R, t, img_h, w_person=W_PERSON, offset=0.11):
    """Person floor point in the base frame, or None. Drop-in for the node's person estimate."""
    x1, y1, x2, y2 = box
    if y2 < img_h - 1 - EDGE_PX:                       # feet visible: the node's rule
        return node_rule(box, K, R, t, offset)
    edge = estimate_floor_point((x1, y1, x2, img_h - 1), K, R, t)    # where the bottom row meets the floor
    if edge is None or x1 <= EDGE_PX or x2 >= K[2] * 2 - 1 - EDGE_PX:  # also cut at a side: width is wrong
        return edge                                    # all we know: no farther than this
    d = np.array([edge[0] - t[0], edge[1] - t[1]])     # bearing of the box's center column
    edge_rng = np.hypot(*d)
    rng = min(w_person * K[0] / max(x2 - x1, 1.0), edge_rng)   # horizontal range from the camera
    return np.array([t[0] + d[0] / edge_rng * rng, t[1] + d[1] / edge_rng * rng, 0.0])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--model", default="duck")
    ap.add_argument("--backend", default="onnxruntime")
    ap.add_argument("--scale", type=float, default=0.5, help="0.5 = 640x360, the node's live size")
    ap.add_argument("--cuts", default="0.15,0.3,0.45,0.6", help="fractions of the person box height cut off at the bottom")
    ap.add_argument("--w-person", type=float, default=W_PERSON)
    ap.add_argument("--max-frames", type=int, default=0)
    ap.add_argument("--out", default="")
    a = ap.parse_args()

    import cv2
    from duck_perception.detector import CLASSES, Detector, resolve_model
    from duck_perception.tools.offline_check import K_from, camera_in_base, iou

    coco = json.load(open(os.path.join(a.data, "annotations.json")))
    gt = {}
    for g in coco["annotations"]:
        x, y, w, h = (v * a.scale for v in g["bbox"])
        gt.setdefault(g["image_id"], []).append((g["category_id"] - 1, (x, y, x + w, y + h)))
    metas = [json.loads(line) for line in open(os.path.join(a.data, "meta.jsonl"))]
    det = Detector(resolve_model(a.model), a.backend)
    pi = CLASSES.index("person")
    cuts = [float(c) for c in a.cuts.split(",")]
    rows, used = [], 0
    for m in metas:
        boxes = [b for c, b in gt.get(m["image_id"], []) if c == pi]
        if len(m["people"]) != 1 or len(boxes) != 1:
            continue
        gbox = boxes[0]
        H = m["H"] * a.scale
        if gbox[3] >= H - 3 or gbox[3] - gbox[1] < 30:     # feet in frame, not tiny
            continue
        rgb = cv2.imread(os.path.join(a.data, "images", m["file_name"]))[..., ::-1]
        rgb = np.ascontiguousarray(cv2.resize(rgb, None, fx=a.scale, fy=a.scale, interpolation=cv2.INTER_AREA))
        mm = dict(m, W=rgb.shape[1], H=rgb.shape[0])
        K = K_from(mm)
        R, t, to_base = camera_in_base(mm)
        feet = to_base(m["people"][0]["feet"])[:2]
        rng = float(np.hypot(*feet))
        dets, _ = det(rgb, 0.5)
        cand = [(s_, b) for c, s_, b in dets if c == pi and iou(b, gbox) >= 0.5]
        if not cand:
            continue
        box = max(cand, key=lambda sb: sb[0])[1]
        bh = box[3] - box[1]
        for cut in [0.0] + cuts:
            y_cut = box[3] - cut * bh if cut > 0 else mm["H"]      # new bottom of the image (px)
            cb = (box[0], box[1], box[2], min(box[3], y_cut - 1))
            row = {"frame": m["image_id"], "cut": cut, "range_true": round(rng, 3)}
            for name, p in (("node", node_rule(cb, K, R, t)),
                            ("fixed", estimate_person(cb, K, R, t, y_cut, a.w_person))):
                if p is not None:
                    row[f"{name}_range_err"] = round(float(np.hypot(*p[:2]) - rng), 3)
                    row[f"{name}_pos_err"] = round(float(np.hypot(*(p[:2] - feet))), 3)
            rows.append(row)
        used += 1
        if a.max_frames and used >= a.max_frames:
            break

    summary = {"people": used, "w_person": a.w_person, "input": f"{int(1280 * a.scale)}x{int(720 * a.scale)}"}
    for cut in [0.0] + cuts:
        rs = [r for r in rows if r["cut"] == cut]
        s = {"n": len(rs)}
        for name in ("node", "fixed"):
            e = [r[f"{name}_pos_err"] for r in rs if f"{name}_pos_err" in r]
            sr = [r[f"{name}_range_err"] for r in rs if f"{name}_range_err" in r]
            if e:
                s[name] = {"n": len(e), "pos_err_median": round(float(np.median(e)), 3),
                           "pos_err_p90": round(float(np.percentile(e, 90)), 3),
                           "range_err_median": round(float(np.median(sr)), 3),
                           "share_over_0.3m": round(float(np.mean(np.array(e) > 0.3)), 2),
                           "share_reported_too_far": round(float(np.mean(np.array(sr) > 0.1)), 2)}
        summary[f"cut_{cut:g}"] = s
    print(json.dumps(summary, indent=1))
    if a.out:
        json.dump({"summary": summary, "rows": rows}, open(a.out, "w"))


if __name__ == "__main__":
    main()
