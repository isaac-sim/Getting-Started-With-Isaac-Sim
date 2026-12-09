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

"""Show a detector's missed balls on one set as a contact sheet, tagged with box size, light level and blur.

Run (course venv):
  python misses.py --data ~/microduck/synthetic-data/datasets/dim_new_floors_blur --model fixed=~/microduck/synthetic-data/models/duck_ball_person_fixed_lighting.onnx
  python misses.py --data DIR --model NAME=FILE.onnx [--thr 0.5] [--max 40] [--out sheet.jpg]

If evaluate.py already saved this model's detections for this set (results/dets_NAME_SET.json),
they are reused; otherwise the model runs on every frame.

Each tile is a crop around one missed ball: the red box is the label, yellow boxes are what the
detector drew there at score >= --thr. The tag under it reads: box size (longest side, px),
light level of the frame, the mean brightness of the ball's own pixels (0-255), and 'blur' when the
frame has motion blur, 'edge' when the ball is cut off by the frame edge. Dark crops are brightened for viewing (gamma), the numbers are not.
The table at the end counts misses (and all balls) by box size and light level.
"""
import argparse, json, os, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from evaluate import Detector, load_set, match, iou, SIZE_BINS

HOME = os.path.expanduser("~/microduck/synthetic-data")
# Light level of a frame = its mean brightness (0-255). The held-out set's frames sit mostly above 80,
# the dim/warm sets' mostly below 60.
LIGHT_BINS = [("dark <30", 0, 30), ("dim 30-80", 30, 80), ("bright >=80", 80, 256)]
TILE, CAP = 180, 34


def light_level(v):
    return next(n for n, lo, hi in LIGHT_BINS if lo <= v < hi)


def size_bin(px):
    return next(n for n, lo, hi in SIZE_BINS if lo <= px < hi)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", default=f"{HOME}/datasets/dim_new_floors_blur")
    ap.add_argument("--model", default=f"fixed={HOME}/models/duck_ball_person_fixed_lighting.onnx", help="NAME=FILE.onnx")
    ap.add_argument("--thr", type=float, default=0.5)
    ap.add_argument("--max", type=int, default=40, help="most tiles on the sheet (the table counts every miss)")
    ap.add_argument("--results", default=f"{HOME}/results", help="where evaluate.py saved detections")
    ap.add_argument("--out", default="", help="contact sheet path (default results/misses_NAME_SET.jpg)")
    a = ap.parse_args()

    data = os.path.expanduser(a.data).rstrip("/"); sname = os.path.basename(data)
    name, path = a.model.split("=", 1)
    res = os.path.expanduser(a.results); os.makedirs(res, exist_ok=True)
    ims, gts = load_set(data)

    saved = os.path.join(res, f"dets_{name}_{sname}.json")
    if os.path.exists(saved):
        dets = {int(k): v for k, v in json.load(open(saved)).items()}
        print(f"Using saved detections {saved}")
    else:
        det = Detector(path)
        dets = {im["id"]: det(Image.open(os.path.join(data, "images", im["file_name"]))) for im in ims}
        json.dump(dets, open(saved, "w"))

    rows, _ = match(ims, gts, dets, 1, a.thr)          # one (frame, labeled ball, found?) row per ball
    table, misses, frame_lum = {}, [], {}
    for im, g, hit in rows:
        if im["id"] not in frame_lum:
            gray = np.asarray(Image.open(os.path.join(data, "images", im["file_name"])).convert("L"), np.float32)
            frame_lum[im["id"]] = (gray.mean(), gray)
        lum, gray = frame_lum[im["id"]]
        x, y, w, h = [int(round(v)) for v in g["bbox"]]
        crop = gray[max(0, y):y + max(1, h), max(0, x):x + max(1, w)]
        m = dict(im=im, g=g, size=max(g["bbox"][2:]), lum=lum,
                 ball_lum=float(crop.mean()) if crop.size else lum, blur=bool(im.get("blur", False)),
                 edge=x <= 1 or y <= 1 or x + w >= im["width"] - 1 or y + h >= im["height"] - 1)
        key = (size_bin(m["size"]), light_level(lum))
        t = table.setdefault(key, [0, 0]); t[1] += 1
        if not hit:
            t[0] += 1
            misses.append(m)

    # Table: misses / balls per size bin x light level.
    print(f"\n{name} on {sname}: {len(misses)} of {len(rows)} balls missed at score >= {a.thr}")
    print("misses / balls".ljust(16) + "".join(n.ljust(16) for n, _, _ in LIGHT_BINS) + "all")
    for sb, _, _ in SIZE_BINS:
        cells = [table.get((sb, lb), [0, 0]) for lb, _, _ in LIGHT_BINS]
        tot = [sum(c[0] for c in cells), sum(c[1] for c in cells)]
        print(sb.ljust(16) + "".join(f"{c[0]:3d} / {c[1]:<9d}" for c in cells) + f"{tot[0]:3d} / {tot[1]}")
    nb = sum(m["blur"] for m in misses)
    small_dark = sum(m["size"] < 32 and m["lum"] < 80 for m in misses)
    ne = sum(m["edge"] for m in misses)
    print(f"blurred frames: {nb} of {len(misses)} misses;  under 32 px and dark or dim: {small_dark} of {len(misses)};"
          f"  cut off at the frame edge: {ne} of {len(misses)}")

    # Contact sheet, smallest balls first (the usual failure), one tile per miss.
    misses.sort(key=lambda m: m["size"])
    show = misses[:a.max]
    cols = 8
    rws = max(1, (len(show) + cols - 1) // cols)
    sheet = Image.new("RGB", (cols * TILE, 30 + rws * (TILE + CAP)), (24, 24, 24))
    d = ImageDraw.Draw(sheet)
    d.text((8, 8), f"{name} misses on {sname} (score >= {a.thr}): {len(show)} of {len(misses)} shown, smallest first. "
                   f"Red = label, yellow = detector's box. Crops brightened for viewing.", fill=(230, 230, 230))
    for k, m in enumerate(show):
        img = Image.open(os.path.join(data, "images", m["im"]["file_name"])).convert("RGB")
        x, y, w, h = m["g"]["bbox"]
        half = max(48, 1.3 * max(w, h))                 # crop with some context around the ball
        cx, cy = x + w / 2, y + h / 2
        box = (cx - half, cy - half, cx + half, cy + half)
        s = TILE / (2 * half)
        tile = img.crop(tuple(int(v) for v in box)).resize((TILE, TILE), Image.BILINEAR)
        tile = Image.fromarray((255 * (np.asarray(tile) / 255.0) ** 0.5).astype(np.uint8))   # lift shadows
        td = ImageDraw.Draw(tile)
        for p in dets.get(m["im"]["id"], []):
            if p["category_id"] == 1 and p["score"] >= a.thr and iou(p["bbox"], [box[0], box[1], 2 * half, 2 * half]) > 0:
                px, py, pw, ph = p["bbox"]
                td.rectangle([(px - box[0]) * s, (py - box[1]) * s, (px + pw - box[0]) * s, (py + ph - box[1]) * s],
                             outline=(255, 220, 0), width=2)
        td.rectangle([(x - box[0]) * s, (y - box[1]) * s, (x + w - box[0]) * s, (y + h - box[1]) * s],
                     outline=(255, 40, 40), width=2)
        ox, oy = (k % cols) * TILE, 30 + (k // cols) * (TILE + CAP)
        sheet.paste(tile, (ox, oy))
        d.text((ox + 4, oy + TILE + 3), f"{m['size']:.0f} px  {light_level(m['lum']).split()[0]}"
                                        f"{'  blur' if m['blur'] else ''}{'  edge' if m['edge'] else ''}", fill=(255, 255, 255))
        d.text((ox + 4, oy + TILE + 17), f"frame {m['lum']:.0f}  ball {m['ball_lum']:.0f}", fill=(170, 170, 170))
    out = os.path.expanduser(a.out) if a.out else os.path.join(res, f"misses_{name}_{sname}.jpg")
    sheet.save(out, quality=85)
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
