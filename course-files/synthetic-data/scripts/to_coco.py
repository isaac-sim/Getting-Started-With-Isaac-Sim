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

"""Turn a generate.py run (Replicator BasicWriter output) into a COCO dataset for training.

  python3 to_coco.py ~/microduck/synthetic-data/datasets/seeded_500
  python3 to_coco.py ~/microduck/synthetic-data/datasets/seeded_500 --out ~/microduck/synthetic-data/datasets/seeded_500_coco

Writes <out>/annotations.json and <out>/images/000000.jpg ... in the same format as the
course's datasets: categories ball = 1 and person = 2; toys and look-alikes get no box.
Default <out> is <run>_coco. Needs numpy and Pillow, no Isaac Sim.

Boxes are dropped the same way the course's sets dropped them:
  - narrower or shorter than 4 px (a sliver at the frame edge, or a ball too far to see);
  - a person smaller than 150 px in area (a hand or a foot at the edge);
  - more than 90% hidden behind something, when the writer recorded occlusion.
If params.jsonl is in the run, each image also gets the run's seed, its frame number and a
"placed" list (e.g. "sphere62mm@1.40m", "Golf@0.80m") that coverage.py reads ball distances from.
"""
import argparse, glob, json, os, shutil
import numpy as np
from PIL import Image

CATEGORIES = {"ball": 1, "person": 2}
MIN_SIDE_PX, MIN_PERSON_AREA, MAX_OCCLUSION = 4, 150, 0.9

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("run", help="run folder from generate.py")
ap.add_argument("--out", default=None, help="COCO folder to write (default: <run>_coco)")
ap.add_argument("--quality", type=int, default=92, help="JPEG quality")
args = ap.parse_args()
run = os.path.expanduser(args.run).rstrip("/")
out = os.path.expanduser(args.out or run + "_coco")
os.makedirs(os.path.join(out, "images"), exist_ok=True)

params = {}
if os.path.exists(os.path.join(run, "params.jsonl")):
    for line in open(os.path.join(run, "params.jsonl")):
        p = json.loads(line)
        params[p["frame"]] = p

coco = {"info": {"description": "Microduck head-camera ball/person", "source_run": run},
        "categories": [{"id": i, "name": n} for n, i in CATEGORIES.items()], "images": [], "annotations": []}
dropped = {"tiny": 0, "small person": 0, "hidden": 0}
for png in sorted(glob.glob(os.path.join(run, "rgb_*.png"))):
    frame = int(os.path.basename(png)[4:-4])
    tag = f"{frame:06d}"
    img = Image.open(png).convert("RGB")
    img.save(os.path.join(out, "images", tag + ".jpg"), quality=args.quality)
    entry = {"id": frame, "file_name": tag + ".jpg", "width": img.width, "height": img.height}
    if frame in params and "lighting" in params[frame]:   # generate.py runs; render_first.py writes a shorter record
        p = params[frame]
        entry.update(seed=p["seed"], frame=frame, lighting=p["lighting"]["mode"],
                     placed=[f"{'sphere%.0fmm' % b['diameter_mm'] if b['type'] == 'sphere' else b['type']}@{b['distance_m']:.2f}m"
                             for b in p["balls"]["list"]])
    coco["images"].append(entry)

    boxes = np.load(os.path.join(run, f"bounding_box_2d_tight_{tag}.npy"))
    labels = json.load(open(os.path.join(run, f"bounding_box_2d_tight_labels_{tag}.json")))
    for row in boxes:
        name = labels.get(str(int(row["semanticId"])), {}).get("class", "").split(",")[0].strip()
        if name not in CATEGORIES:
            continue                          # toys, the wooden ball and rings: in the picture, no box
        x0, y0, x1, y1 = (float(row[k]) for k in ("x_min", "y_min", "x_max", "y_max"))
        w, h = x1 - x0 + 1, y1 - y0 + 1       # BasicWriter boxes are inclusive pixel ranges
        occ = float(row["occlusionRatio"]) if "occlusionRatio" in row.dtype.names else -1.0
        if w < MIN_SIDE_PX or h < MIN_SIDE_PX:
            dropped["tiny"] += 1
            continue
        if name == "person" and w * h < MIN_PERSON_AREA:
            dropped["small person"] += 1
            continue
        if occ > MAX_OCCLUSION:
            dropped["hidden"] += 1
            continue
        coco["annotations"].append({"id": len(coco["annotations"]) + 1, "image_id": frame,
                                    "category_id": CATEGORIES[name], "bbox": [x0, y0, w, h],
                                    "area": w * h, "iscrowd": 0, "occlusion": occ})

json.dump(coco, open(os.path.join(out, "annotations.json"), "w"))
if os.path.exists(os.path.join(run, "meta.jsonl")):      # generate.py --meta: ground truth for offline_check
    shutil.copy(os.path.join(run, "meta.jsonl"), out)
count = {n: sum(a["category_id"] == i for a in coco["annotations"]) for n, i in CATEGORIES.items()}
print(f"{len(coco['images'])} images, {count['ball']} ball boxes, {count['person']} person boxes -> {out}")
print("dropped: " + ", ".join(f"{k} {v}" for k, v in dropped.items()))
