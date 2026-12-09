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

"""Score the off-the-shelf COCO detector on the duck's held-out frames: ball and person recall.

Run (course venv):
  python score_baseline.py                          # 50 frames, score threshold 0.5
  python score_baseline.py --frames 200 --thr 0.3   # more frames, a lower threshold
  python score_baseline.py --sweep 0.3,0.5,0.7,0.9  # recall and false alarms at each threshold

The detector is RT-DETR trained on COCO photos (rtdetr_v2_r18_coco.onnx). It knows 80 classes;
we read its 'sports ball' boxes as ball and its 'person' boxes as person, and ignore the rest.
A ball counts as found when a box overlaps its labeled box by IoU >= 0.5 with a score >= the threshold.
The script also lists the frames with missed balls, so you can open a few of them.
"""
import argparse, os, sys, time
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from evaluate import Detector, load_set, match   # same scoring as evaluate.py

HOME = os.path.expanduser("~/microduck/synthetic-data")


def score(ims, gts, dets, thr):
    """Recall, found, total and false alarms for ball (1) and person (2) at one threshold."""
    out, ball_rows = {}, []
    for cid, name in ((1, "ball"), (2, "person")):
        rows, false_alarms = match(ims, gts, dets, cid, thr)
        found = sum(hit for _, _, hit in rows)
        out[name] = (found / max(1, len(rows)), found, len(rows), false_alarms)
        if cid == 1:
            ball_rows = rows          # one (frame, labeled box, found?) row per ball
    return out, ball_rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", default=f"{HOME}/datasets/held_out", help="COCO folder (annotations.json + images/)")
    ap.add_argument("--model", default=f"{HOME}/models/rtdetr_v2_r18_coco.onnx")
    ap.add_argument("--frames", type=int, default=50, help="how many frames to score (0 = all)")
    ap.add_argument("--thr", type=float, default=0.5, help="score threshold: boxes below it are ignored")
    ap.add_argument("--sweep", default="", help="comma-separated thresholds, e.g. 0.3,0.5,0.7,0.9")
    ap.add_argument("--device", default="auto", choices=["auto", "cpu", "gpu"])
    a = ap.parse_args()

    data = os.path.expanduser(a.data)
    ims, gts = load_set(data, a.frames)
    det = Detector(a.model, a.device)
    print(f"Scoring {len(ims)} frames of {data} on the {det.device} ...")

    # Run the detector once per frame and keep every box above 0.01, so any threshold can be scored later.
    dets, t0 = {}, time.time()
    for im in ims:
        dets[im["id"]] = det(Image.open(os.path.join(data, "images", im["file_name"])))
    ms = 1000 * (time.time() - t0) / max(1, len(ims))
    print(f"{ms:.0f} ms per frame\n")

    if a.sweep:
        print("threshold  ball recall  (found/total)  ball false alarms  person recall  person false alarms")
        for thr in [float(t) for t in a.sweep.split(",")]:
            r, _ = score(ims, gts, dets, thr)
            b, p = r["ball"], r["person"]
            print(f"{thr:9.2f}  {b[0]:11.2f}  ({b[1]:3d}/{b[2]:3d})      {b[3]:17d}  {p[0]:13.2f}  {p[3]:19d}")
        return

    r, ball_rows = score(ims, gts, dets, a.thr)
    for name in ("ball", "person"):
        rec, found, total, fa = r[name]
        print(f"{name:6s} recall {rec:.2f}  ({found} of {total} found)   false alarms {fa}")
    boxes = sum(1 for v in dets.values() for d in v if d["score"] >= a.thr)
    print(f"boxes drawn at score >= {a.thr}: {boxes} in {len(ims)} frames")

    # Frames with missed balls, largest miss first: open a few of these in an image viewer.
    missed = sorted(((im, g) for im, g, hit in ball_rows if not hit), key=lambda t: -max(t[1]["bbox"][2:]))
    print(f"\nMissed balls ({len(missed)}), box size = longest side in pixels:")
    for im, g in missed[:15]:
        print(f"  images/{im['file_name']}  box {max(g['bbox'][2:]):.0f} px at x={g['bbox'][0]:.0f}, y={g['bbox'][1]:.0f}")
    if len(missed) > 15:
        print(f"  ... and {len(missed) - 15} more")


if __name__ == "__main__":
    main()
