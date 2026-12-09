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

"""Is detector X really better than detector Y on a set? Recall difference with a 95% interval.

Run (course venv), after evaluate.py has saved detections for both models on the set:
  python compare.py --data ~/microduck/synthetic-data/datasets/dim_new_floors_blur --a randomized --b fixed
  python compare.py --data DIR --a NAME --b NAME [--cls ball|person] [--thr 0.5] [--split-blur]

Both detectors were scored on the same frames, so we compare them frame by frame (a paired test):
draw the frames again at random with replacement 2,000 times (a bootstrap), recompute
recall(A) - recall(B) each time, and report the middle 95% of those differences.
If the interval does not include 0, the gap is bigger than the luck of which frames were drawn.
--split-blur also reports sharp and motion-blurred frames separately.
"""
import argparse, json, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from evaluate import load_set, match

HOME = os.path.expanduser("~/microduck/synthetic-data")


def per_frame_hits(ims, gts, dets, cid, thr):
    """For each frame: (balls found, balls labeled)."""
    rows, _ = match(ims, gts, dets, cid, thr)
    found, total = {}, {}
    for im, _, hit in rows:
        found[im["id"]] = found.get(im["id"], 0) + hit
        total[im["id"]] = total.get(im["id"], 0) + 1
    ids = [im["id"] for im in ims]
    return np.array([found.get(i, 0) for i in ids]), np.array([total.get(i, 0) for i in ids])


def paired(ims, gts, da, db, cid, thr, n_boot=2000, seed=0):
    fa, tot = per_frame_hits(ims, gts, da, cid, thr)
    fb, _ = per_frame_hits(ims, gts, db, cid, thr)
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, len(ims), size=(n_boot, len(ims)))        # resampled frame indices
    t = tot[pick].sum(1).clip(min=1)
    diffs = (fa[pick].sum(1) - fb[pick].sum(1)) / t
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    n = max(1, tot.sum())
    return fa.sum() / n, fb.sum() / n, (fa.sum() - fb.sum()) / n, lo, hi, int(tot.sum())


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", default=f"{HOME}/datasets/dim_new_floors_blur")
    ap.add_argument("--a", default="randomized", help="model name used with evaluate.py --model NAME=...")
    ap.add_argument("--b", default="fixed")
    ap.add_argument("--cls", default="ball", choices=["ball", "person"])
    ap.add_argument("--thr", type=float, default=0.5)
    ap.add_argument("--results", default=f"{HOME}/results", help="where evaluate.py saved detections")
    ap.add_argument("--split-blur", action="store_true")
    a = ap.parse_args()

    data = os.path.expanduser(a.data).rstrip("/"); sname = os.path.basename(data)
    res = os.path.expanduser(a.results)
    load = lambda n: {int(k): v for k, v in json.load(open(os.path.join(res, f"dets_{n}_{sname}.json"))).items()}
    da, db = load(a.a), load(a.b)
    ims, gts = load_set(data)
    ims = [im for im in ims if im["id"] in da and im["id"] in db]     # frames both models were run on
    cid = 1 if a.cls == "ball" else 2

    groups = [("all frames", ims)]
    if a.split_blur:
        groups += [("sharp", [im for im in ims if not im.get("blur")]), ("blurred", [im for im in ims if im.get("blur")])]
    print(f"{a.cls} recall on {sname}, score >= {a.thr}, {len(ims)} frames")
    for label, sub in groups:
        if not sub:
            continue
        ra, rb, d, lo, hi, n = paired(sub, gts, da, db, cid, a.thr)
        verdict = "gap is real" if lo > 0 or hi < 0 else "interval includes 0: could be chance"
        print(f"  {label:10s} (n {n:4d})  {a.a} {ra:.3f}  {a.b} {rb:.3f}  {a.a}-{a.b} {d:+.3f}  "
              f"95% interval [{lo:+.3f}, {hi:+.3f}]  {verdict}")


if __name__ == "__main__":
    main()
