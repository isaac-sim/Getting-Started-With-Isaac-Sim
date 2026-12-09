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

"""Count what a dataset covers: ball size on screen, ball distance, light level, person present.

  python3 coverage.py ~/microduck/synthetic-data/datasets/seeded_500_coco
  python3 coverage.py ~/microduck/synthetic-data/datasets/seeded_500_coco/annotations.json
  python3 coverage.py seeded_500_coco far_topup_coco --labels before after --png coverage.png

Each input is a COCO folder or annotations.json (from to_coco.py or the course's sets),
or a generate.py run folder (it reads the BasicWriter files and params.jsonl directly).
With two or more inputs, each later input is added to the ones before it, so you can see what a
top-up changes: "before" is the first input, "after" is the first plus the second, and so on.

Prints a table per input and saves one bar chart per question in coverage.png.
Needs numpy and Pillow, no Isaac Sim.

  ball size     longest side of each ball box: <16, 16-32, 32-64, >=64 px
  ball distance from the "placed" list (e.g. "Golf@0.80m"): 0.2-0.5, 0.5-1, 1-2, 2-3, >=3 m
  light level   mean brightness of each image (0-255): <60, 60-110, 110-160, >=160.
                Needs the images; skipped with a message when a set has labels only.
  person        frames with a person box, frames without

  --cross       also print ball distance x light level: how many balls fall in each pair of bins.
                One-variable counts can all look fine while a combination (far AND dark) is empty.
"""
import argparse, json, os, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BINS = {
    "ball size (px, longest side)": ([16, 32, 64], ["<16", "16-32", "32-64", ">=64"]),
    "ball distance (m)": ([0.5, 1, 2, 3], ["0.2-0.5", "0.5-1", "1-2", "2-3", ">=3"]),
    "light level (mean brightness)": ([60, 110, 160], ["<60", "60-110", "110-160", ">=160"]),
    "person in frame": (None, ["yes", "no"]),
}
BALL_NAME = re.compile(r"^(sphere|SRBall|Golf|PingPong|ToyBall|Billiard|Ball)", re.I)

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("inputs", nargs="+", help="COCO folders, annotations.json files or generate.py run folders")
ap.add_argument("--labels", nargs="+", help="a name for each input (default: folder names)")
ap.add_argument("--png", default="coverage.png", help="chart to write")
ap.add_argument("--max-images", type=int, default=2000, help="images to sample for light level")
ap.add_argument("--cross", action="store_true", help="also print a ball distance x light level table")
args = ap.parse_args()


def load(path):
    """Return a list of frames: {ball_sizes, ball_distances, person, image path or None}."""
    path = os.path.expanduser(path).rstrip("/")
    if os.path.isdir(path) and os.path.exists(os.path.join(path, "params.jsonl")) \
            and not os.path.exists(os.path.join(path, "annotations.json")):
        return load_run(path)
    ann = path if path.endswith(".json") else os.path.join(path, "annotations.json")
    d = json.load(open(ann))
    img_dir = os.path.join(os.path.dirname(ann), "images")
    frames = {}
    for im in d["images"]:
        dists = [float(s.rsplit("@", 1)[1].rstrip("m")) for s in im.get("placed", [])
                 if "@" in s and BALL_NAME.match(s)]
        f = os.path.join(img_dir, im["file_name"])
        frames[im["id"]] = {"sizes": [], "dists": dists, "person": False, "image": f if os.path.exists(f) else None}
    for a in d["annotations"]:
        if a["category_id"] == 1:
            frames[a["image_id"]]["sizes"].append(max(a["bbox"][2], a["bbox"][3]))
        elif a["category_id"] == 2:
            frames[a["image_id"]]["person"] = True
    return list(frames.values())


def load_run(run):
    """A generate.py run folder: boxes from the BasicWriter .npy files, distances from params.jsonl."""
    frames = []
    for line in open(os.path.join(run, "params.jsonl")):
        p = json.loads(line)
        tag = f"{p['frame']:06d}"
        boxes = np.load(os.path.join(run, f"bounding_box_2d_tight_{tag}.npy"))
        labels = json.load(open(os.path.join(run, f"bounding_box_2d_tight_labels_{tag}.json")))
        fr = {"sizes": [], "dists": [b["distance_m"] for b in p["balls"]["list"]], "person": False,
              "image": os.path.join(run, f"rgb_{tag}.png")}
        for r in boxes:
            name = labels.get(str(int(r["semanticId"])), {}).get("class", "")
            w, h = r["x_max"] - r["x_min"] + 1, r["y_max"] - r["y_min"] + 1
            if w < 4 or h < 4:
                continue                       # the same rule to_coco.py uses
            if name == "ball":
                fr["sizes"].append(float(max(w, h)))
            elif name == "person" and w * h >= 150:
                fr["person"] = True
        frames.append(fr)
    return frames


def brightness(frames):
    """Mean brightness of up to --max-images images (evenly spaced), or None if there are none."""
    files = [f["image"] for f in frames if f["image"]]
    if not files:
        return None
    step = max(1, len(files) // args.max_images)
    return [float(np.asarray(Image.open(f).convert("L").reduce(4)).mean()) for f in files[::step]]


def counts(values, edges, n):
    return list(np.bincount(np.digitize(values, edges), minlength=n)[:n]) if values else [0] * n


labels = args.labels or [os.path.basename(os.path.dirname(p) if p.endswith(".json") else p.rstrip("/")) for p in args.inputs]
sets, acc = [], []
for path, name in zip(args.inputs, labels):
    acc = acc + load(path)                     # each input adds to the ones before it
    sets.append((name if len(sets) == 0 else f"{name} (cumulative)", list(acc)))

table = {}
for name, frames in sets:
    sizes = [s for f in frames for s in f["sizes"]]
    dists = [d for f in frames for d in f["dists"]]
    light = brightness(frames)
    row = {
        "ball size (px, longest side)": counts(sizes, BINS["ball size (px, longest side)"][0], 4),
        "ball distance (m)": counts(dists, BINS["ball distance (m)"][0], 5) if dists else None,
        "light level (mean brightness)": counts(light, BINS["light level (mean brightness)"][0], 4) if light else None,
        "person in frame": [sum(f["person"] for f in frames), sum(not f["person"] for f in frames)],
    }
    table[name] = row
    print(f"\n== {name}: {len(frames)} frames, {len(sizes)} ball boxes")
    for q, c in row.items():
        names = BINS[q][1]
        if c is None:
            why = "no images in this set and no brightness recorded" if q.startswith("light") else "no 'placed' distances"
            print(f"  {q:32s} skipped ({why})")
            continue
        tot = max(1, sum(c))
        print(f"  {q:32s} " + "  ".join(f"{n}: {v} ({v / tot:.0%})" for n, v in zip(names, c)))

# ---- chart: one panel per question, one bar color per input
COLOURS = [(70, 120, 200), (235, 140, 40), (90, 170, 90), (180, 80, 160)]
panels = [q for q in BINS if any(table[n][q] is not None for n in table)]
PW, PH, M = 520, 300, 46
W, H = PW * 2, PH * ((len(panels) + 1) // 2) + 40
img = Image.new("RGB", (W, H), "white")
g = ImageDraw.Draw(img)
try:
    font = ImageFont.truetype("DejaVuSans.ttf", 15)
    small = ImageFont.truetype("DejaVuSans.ttf", 12)
except OSError:
    font = small = ImageFont.load_default()
for k, (name, _) in enumerate(sets):
    g.rectangle([12 + 260 * k, 12, 26 + 260 * k, 26], fill=COLOURS[k % 4])
    g.text((32 + 260 * k, 11), name, fill="black", font=small)
for i, q in enumerate(panels):
    x0, y0 = PW * (i % 2), 40 + PH * (i // 2)
    g.text((x0 + M, y0 + 6), q + "  (share of " + ("frames" if "light" in q or "person" in q else "balls") + ")", fill="black", font=font)
    names = BINS[q][1]
    shares = [[v / max(1, sum(table[n][q])) for v in table[n][q]] if table[n][q] else None for n, _ in sets]
    top = max(max(s) for s in shares if s) or 1
    bx0, by0, bx1, by1 = x0 + M, y0 + 34, x0 + PW - 20, y0 + PH - 40
    g.line([bx0, by1, bx1, by1], fill="black")
    slot = (bx1 - bx0) / len(names)
    bw = slot * 0.8 / len(sets)
    for j, nm in enumerate(names):
        g.text((bx0 + slot * j + slot / 2 - 18, by1 + 6), nm, fill="black", font=small)
        for k, s in enumerate(shares):
            if not s:
                continue
            left = bx0 + slot * j + slot * 0.1 + bw * k
            top_y = by1 - (by1 - by0 - 16) * s[j] / top
            g.rectangle([left, top_y, left + bw - 2, by1], fill=COLOURS[k % 4])
            g.text((left, top_y - 14), f"{s[j]:.0%}", fill="black", font=small)
img.save(os.path.expanduser(args.png))

if args.cross:
    dl, ll = BINS["ball distance (m)"], BINS["light level (mean brightness)"]
    for name, frames in sets:
        grid = np.zeros((len(dl[1]), len(ll[1])), int)
        for f in frames:
            if not f["image"] or not f["dists"]:
                continue
            lum = float(np.asarray(Image.open(f["image"]).convert("L").reduce(4)).mean())
            j = int(np.digitize([lum], ll[0])[0])
            for d in f["dists"]:
                grid[int(np.digitize([d], dl[0])[0]), j] += 1
        if not grid.any():
            print(f"\n{name}: no images or no distances, so no cross table")
            continue
        print(f"\n== {name}: balls by distance (rows) x light level (columns)")
        print("  " + " " * 10 + "".join(f"{c:>10s}" for c in ll[1]))
        for i, r in enumerate(dl[1]):
            print(f"  {r + ' m':10s}" + "".join(f"{v:10d}" for v in grid[i]))
        empty = [f"{dl[1][i]} m x {ll[1][j]}" for i in range(len(dl[1]) - 1) for j in range(len(ll[1])) if grid[i, j] == 0]
        if empty:
            print("  EMPTY: " + ", ".join(empty))
print(f"\nchart: {args.png}")
