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

"""Collect `sim_demo.py --walk-test` runs into one CSV: one row per 30 s walk.

  python3 collect_walk_runs.py RUNS_DIR OUT.csv

RUNS_DIR holds one folder per walk, named vx<speed>_vd<vel_delay>_s<seed>, each with the
result.json and trace.json that sim_demo.py wrote. A walk counts as a fall when the trunk tilts
more than 60 degrees from upright (projected gravity z above -0.5) or the trunk height drops
below 0.06 m, the same rule sim_demo.py uses. Only the first 30 s of each trace count.
"""
import csv
import glob
import json
import math
import os
import re
import sys

WALK_S = 30.0


def rows(runs_dir):
    for d in sorted(glob.glob(os.path.join(runs_dir, "vx*_vd*_s*"))):
        m = re.match(r"vx([\d.]+)_vd(\d+)_s(\d+)$", os.path.basename(d))
        if not m or not os.path.exists(os.path.join(d, "trace.json")):
            continue
        vx, vd, seed = float(m[1]), int(m[2]), int(m[3])
        trace = json.load(open(os.path.join(d, "trace.json")))
        walk = [r for r in trace if r["t"] <= WALK_S]
        fell_t = next((r["t"] for r in walk if r["gz"] > -0.5 or r["z"] < 0.06), None)
        end = walk[-1] if fell_t is None else next(r for r in walk if r["t"] == fell_t)
        x0, y0 = walk[0]["x"], walk[0]["y"]
        path = sum(math.hypot(b["x"] - a["x"], b["y"] - a["y"]) for a, b in zip(walk, walk[1:]) if b["t"] <= end["t"])
        late = [r for r in walk if r["t"] > 5.0 and r["t"] <= end["t"]]
        speed = sum(r["vbx"] for r in late) / len(late) if late else None
        yield {
            "speed_mps": f"{vx:.2f}", "vel_delay": vd, "seed": seed,
            "fell": str(fell_t is not None).lower(),
            "fall_time_s": "" if fell_t is None else f"{fell_t:.2f}",
            "distance_m": f"{math.hypot(end['x'] - x0, end['y'] - y0):.2f}",
            "path_m": f"{path:.2f}",
            "mean_speed_mps": "" if speed is None else f"{speed:.3f}",
            "start_yaw_rad": json.load(open(os.path.join(d, "result.json")))["start"]["yaw"],
        }


if __name__ == "__main__":
    out = list(rows(sys.argv[1]))
    with open(sys.argv[2], "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(f"{len(out)} runs -> {sys.argv[2]}")
