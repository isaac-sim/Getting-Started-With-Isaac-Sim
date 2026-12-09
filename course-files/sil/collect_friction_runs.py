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

"""Collect `sim_demo.py --walk-test --friction F` runs into one CSV: one row per 30 s walk.

  python3 collect_friction_runs.py RUNS_DIR OUT.csv

RUNS_DIR holds one folder per walk, named f<friction>_s<seed> (for example f0.4_s1), each with the
result.json and trace.json that sim_demo.py wrote. A walk counts as a fall when the trunk tilts more
than 60 degrees from upright (projected gravity z above -0.5) or the trunk height drops below 0.06 m,
the same rule sim_demo.py and collect_walk_runs.py use. Only the first 30 s of each trace count.
An optional prefix before the friction (newton_f0.4_s1) goes in the engine column.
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
    for d in glob.glob(os.path.join(runs_dir, "*f*_s*")):
        m = re.match(r"(?:(\w+?)_)?f([\d.]+)_s(\d+)$", os.path.basename(d))
        if not m or not os.path.exists(os.path.join(d, "trace.json")):
            continue
        engine, friction, seed = m[1] or "physx", float(m[2]), int(m[3])
        trace = json.load(open(os.path.join(d, "trace.json")))
        result = json.load(open(os.path.join(d, "result.json")))
        assert result["friction"] == friction, f"{d}: result.json says friction {result['friction']}"
        walk = [r for r in trace if r["t"] <= WALK_S]
        fell_t = next((r["t"] for r in walk if r["gz"] > -0.5 or r["z"] < 0.06), None)
        end = walk[-1] if fell_t is None else next(r for r in walk if r["t"] == fell_t)
        late = [r for r in walk if 5.0 < r["t"] <= end["t"]]
        speed = sum(r["vbx"] for r in late) / len(late) if late else None
        yield {
            "engine": engine, "friction": f"{friction:g}" + ("" if "." in f"{friction:g}" else ".0"), "seed": seed,
            "fell": str(fell_t is not None).lower(),
            "fall_time_s": "" if fell_t is None else f"{fell_t:.2f}",
            "distance_m": f"{math.hypot(end['x'] - walk[0]['x'], end['y'] - walk[0]['y']):.2f}",
            "mean_speed_mps": "" if speed is None else f"{speed:.3f}",
            "start_yaw_rad": result["start"]["yaw"],
        }


if __name__ == "__main__":
    out = sorted(rows(sys.argv[1]), key=lambda r: (r["engine"] != "physx", r["engine"], -float(r["friction"]), r["seed"]))
    with open(sys.argv[2], "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(f"{len(out)} runs -> {sys.argv[2]}")
