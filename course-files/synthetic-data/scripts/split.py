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

"""Split COCO datasets into train and val so no layout lands in both.

  python3 split.py ~/microduck/synthetic-data/datasets/seeded_500_coco --out ~/microduck/synthetic-data/datasets/split
  python3 split.py RUN_A_coco RUN_B_coco --val 0.1 --out ~/microduck/synthetic-data/datasets/split_ab
  python3 split.py RUN_A_coco RUN_B_coco --by frame --out ...   # the naive way: watch the leakage check

A "layout" is one (seed, frame) pair: where generate.py put the camera, balls, toys and person.
Two runs with the same seed have the same layouts, even if their lighting differs (lighting has its
own random stream). If frame 7 of the bright run goes to train and frame 7 of the dim run goes to val,
val is testing on a layout the model trained on. So split.py groups every image by layout first and
sends whole groups to train or val. Datasets without seed and frame per image (older COCO sets) use
info.args.seed and the image id.

Writes <out>/train/ and <out>/val/, each with annotations.json and images/ (hard links where the
filesystem allows, so no extra disk). Prints the counts and a leakage check.
"""
import argparse, hashlib, json, os, shutil
from collections import defaultdict

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("coco", nargs="+", help="one or more COCO folders (annotations.json + images/)")
ap.add_argument("--out", required=True, help="folder to write train/ and val/ into")
ap.add_argument("--val", type=float, default=0.15, help="share of layouts for val")
ap.add_argument("--salt", default="val", help="change to get a different (still leak-free) split")
ap.add_argument("--by", default="layout", choices=["layout", "frame"],
                help="layout (default): whole layouts go to one side; frame: each image on its own (leaks)")
args = ap.parse_args()


def layout_key(info, img):
    seed = img.get("seed", (info.get("args") or {}).get("seed", "?"))
    return f"{seed}:{img.get('frame', img['id'])}"


def goes_to_val(key):
    """The same layout always lands on the same side, whatever order the datasets come in."""
    h = int(hashlib.sha1(f"{args.salt}:{key}".encode()).hexdigest()[:8], 16)
    return h / 0xFFFFFFFF < args.val


split = {s: {"images": [], "annotations": [], "layouts": set()} for s in ("train", "val")}
categories = None
for src in args.coco:
    src = os.path.expanduser(src).rstrip("/")
    d = json.load(open(os.path.join(src, "annotations.json")))
    categories = categories or d["categories"]
    anns = defaultdict(list)
    for a in d["annotations"]:
        anns[a["image_id"]].append(a)
    tag = os.path.basename(src)
    for img in d["images"]:
        key = layout_key(d["info"], img)
        side = split["val" if goes_to_val(key if args.by == "layout" else f"{src}:{img['id']}") else "train"]
        new_id = len(side["images"])
        side["layouts"].add(key)
        side["images"].append({**img, "id": new_id, "file_name": f"{tag}_{img['file_name']}",
                               "layout": key, "_src": os.path.join(src, "images", img["file_name"])})
        for a in anns[img["id"]]:
            side["annotations"].append({**a, "id": len(side["annotations"]) + 1, "image_id": new_id})

for name, s in split.items():
    folder = os.path.join(os.path.expanduser(args.out), name)
    os.makedirs(os.path.join(folder, "images"), exist_ok=True)
    for img in s["images"]:
        src, dst = img.pop("_src"), os.path.join(folder, "images", img["file_name"])
        if os.path.exists(src) and not os.path.exists(dst):
            try:
                os.link(src, dst)
            except OSError:
                shutil.copy(src, dst)
    json.dump({"info": {"split": name, "sources": args.coco}, "categories": categories,
               "images": s["images"], "annotations": s["annotations"]}, open(os.path.join(folder, "annotations.json"), "w"))
    balls = sum(a["category_id"] == 1 for a in s["annotations"])
    people = sum(a["category_id"] == 2 for a in s["annotations"])
    print(f"{name:5s} {len(s['images']):6d} images  {len(s['layouts']):6d} layouts  {balls:6d} ball boxes  {people:6d} person boxes")

shared = split["train"]["layouts"] & split["val"]["layouts"]
print(f"leakage check: {len(shared)} layouts in both train and val" + (" (OK)" if not shared else " (LEAK)"))
