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

"""Judge each 30 s walk against the pass rule and print one verdict per run.

  python3 walk_verdict.py runs/vx0.25_f0.4_s1/result.json
  python3 walk_verdict.py runs/vx*/result.json

A walk PASSES when both hold:
  - the duck did not fall in the 30 s walk (`fell_at` is None), and
  - its average forward speed after the first 5 s is at least 80% of the commanded speed.
Both numbers are simulator ground truth. The command comes from the folder name (vx0.25_...) or --command.

The `implied` column is how far the command says the duck walks in the 25 s after the first 5 s (command x 25).
The `true` column is how far the simulator says its trunk actually went in the same time, from trace.json.
"""
import argparse
import json
import math
import os
import re

PASS_FRACTION = 0.8
LATE_START_S = 5.0
WALK_S = 30.0


def load(path, command):
    d = os.path.dirname(os.path.abspath(path))
    m = re.search(r"vx([\d.]+)", os.path.basename(d))
    vx = float(m[1]) if m else command
    with open(path) as f:
        r = json.load(f)
    fell, speed, true_m = r["fell_at"], r["mean_body_vx_after_5s"], None
    trace_path = os.path.join(d, "trace.json")
    if os.path.exists(trace_path):     # the 30 s of walking, judged from the per-tick ground truth
        with open(trace_path) as f:
            rows = [x for x in json.load(f) if x["t"] <= WALK_S]
        # the same fall rule as sim_demo.py: trunk tilted past 60 degrees, or trunk height under 6 cm
        fell = next((x["t"] for x in rows if x["gz"] > -0.5 or x["z"] < 0.06), None)
        end = fell if fell is not None else WALK_S
        late = [x for x in rows if LATE_START_S < x["t"] <= end]
        speed = sum(x["vbx"] for x in late) / len(late) if late else None
        if late:
            true_m = math.hypot(late[-1]["x"] - late[0]["x"], late[-1]["y"] - late[0]["y"])
    passed = fell is None and speed is not None and speed >= PASS_FRACTION * vx
    why = "fell" if fell is not None else ("too slow" if not passed else "")
    return {"vx": vx, "friction": r["friction"], "seed": r["seed"], "fell_at": fell, "speed": speed,
            "pass": passed, "why": why, "implied": vx * (WALK_S - LATE_START_S), "true": true_m}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("results", nargs="+")
    ap.add_argument("--command", type=float, default=0.25, help="commanded m/s when the folder name has no vx")
    a = ap.parse_args()
    rows = sorted((load(p, a.command) for p in a.results), key=lambda r: (r["vx"], -r["friction"], r["seed"]))
    print(f"{'command':>7}  {'friction':>8}  {'seed':>4}  {'fell_at':>7}  {'speed':>6}  {'implied m':>9}  {'true m':>6}  verdict")
    for r in rows:
        speed = "-" if r["speed"] is None else f"{r['speed']:.3f}"
        true_m = "-" if r["true"] is None else f"{r['true']:.1f}"
        verdict = "PASS" if r["pass"] else f"FAIL ({r['why']})"
        print(f"{r['vx']:7.2f}  {r['friction']:8.2f}  {r['seed']:4d}  {str(r['fell_at']):>7}  {speed:>6}  "
              f"{r['implied']:9.1f}  {true_m:>6}  {verdict}")
    n = sum(r["pass"] for r in rows)
    print(f"\n{n} of {len(rows)} walks passed")
