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

"""Compare the box labels of two render folders frame by frame (lesson 02).

Run (course venv):
  python diff_labels.py ~/microduck/synthetic-data/datasets/run_a ~/microduck/synthetic-data/datasets/run_b

Both folders come from render_first.py (or any BasicWriter run) with the same --seed, so every frame should
hold the same objects with the same boxes. A frame counts as different when an object has a box in one run
and not the other, or when a box moved by more than --tol pixels. Prints each mismatch and a total.
"""
import argparse, glob, json, os
import numpy as np


def frame_tags(folder):
    """Frame numbers as written in the file names ("000000", "000001", ...)."""
    return sorted(os.path.basename(f)[4:-4] for f in glob.glob(os.path.join(folder, "rgb_*.png")))


def load_frame(folder, tag):
    """Return {prim path: (class, (x_min, y_min, x_max, y_max))} for one frame."""
    rows = np.load(os.path.join(folder, f"bounding_box_2d_tight_{tag}.npy"))
    labels = json.load(open(os.path.join(folder, f"bounding_box_2d_tight_labels_{tag}.json")))
    paths = json.load(open(os.path.join(folder, f"bounding_box_2d_tight_prim_paths_{tag}.json")))
    out = {}
    for r, p in zip(rows, paths):
        cls = labels.get(str(int(r["semanticId"])), {}).get("class", "?")
        out[p] = (cls, (int(r["x_min"]), int(r["y_min"]), int(r["x_max"]), int(r["y_max"])))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("run_a")
    ap.add_argument("run_b")
    ap.add_argument("--tol", type=int, default=1, help="pixels a box edge may move before it counts as different")
    a = ap.parse_args()
    A, B = os.path.expanduser(a.run_a), os.path.expanduser(a.run_b)
    tags = sorted(set(frame_tags(A)) & set(frame_tags(B)))   # a one-frame re-render is compared on that frame only
    n, bad = len(tags), 0
    for tag in tags:
        fa, fb = load_frame(A, tag), load_frame(B, tag)
        problems = []
        for p in sorted(set(fa) | set(fb)):
            if p not in fb:
                problems.append(f"{fa[p][0]} {p} only in run A {fa[p][1]}")
            elif p not in fa:
                problems.append(f"{fb[p][0]} {p} only in run B {fb[p][1]}")
            elif max(abs(u - v) for u, v in zip(fa[p][1], fb[p][1])) > a.tol:
                problems.append(f"{fa[p][0]} {p} moved {fa[p][1]} -> {fb[p][1]}")
        if problems:
            bad += 1
            print(f"frame {tag}: " + "; ".join(problems))
    print(f"{bad} of {n} frames differ")


if __name__ == "__main__":
    main()
