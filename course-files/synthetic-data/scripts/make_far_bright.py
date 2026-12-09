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

"""Build lesson 04's planted dataset: every far ball is in bright light.

  python3 make_far_bright.py ~/microduck/synthetic-data/datasets/seeded_500_coco

Copies a COCO folder (from to_coco.py) to <folder>_far_bright, leaving out every frame that has a
ball 2 m or farther away in an image darker than mean brightness 110. Each one-variable count in
coverage.py still looks reasonable; only the distance x light cross table shows the hole.
"""
import json, os, shutil, sys
import numpy as np
from PIL import Image

src = os.path.expanduser(sys.argv[1]).rstrip("/")
dst = src + "_far_bright"
d = json.load(open(os.path.join(src, "annotations.json")))
keep = []
for im in d["images"]:
    far = any(float(s.rsplit("@", 1)[1].rstrip("m")) >= 2 for s in im.get("placed", []) if "@" in s)
    lum = float(np.asarray(Image.open(os.path.join(src, "images", im["file_name"])).convert("L").reduce(4)).mean())
    if not (far and lum < 110):
        keep.append(im)
ids = {im["id"] for im in keep}
os.makedirs(os.path.join(dst, "images"), exist_ok=True)
for im in keep:
    shutil.copy(os.path.join(src, "images", im["file_name"]), os.path.join(dst, "images", im["file_name"]))
d["images"], d["annotations"] = keep, [a for a in d["annotations"] if a["image_id"] in ids]
json.dump(d, open(os.path.join(dst, "annotations.json"), "w"))
print(f"kept {len(keep)} frames -> {dst}")
