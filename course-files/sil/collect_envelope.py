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

"""Collect a sweep's walks into one CSV, one row per 30 s walk, judged by walk_verdict.py's pass rule.

  python3 collect_envelope.py RUNS_DIR OUT.csv

RUNS_DIR holds one folder per walk, named vx<speed>_f<friction>_s<seed>, each with the result.json and
trace.json that sim_demo.py wrote. Columns: speed command, friction, seed, fell, fall time, mean speed after
5 s, implied and true distance over the same 25 s, and pass.
"""
import csv
import glob
import os
import sys

from walk_verdict import load

FIELDS = ["command_mps", "friction", "seed", "fell", "fall_time_s", "mean_speed_mps", "implied_m", "true_m", "pass"]


def rows(runs_dir):
    for path in glob.glob(os.path.join(runs_dir, "vx*_f*_s*", "result.json")):
        r = load(path, 0.25)
        yield {"command_mps": f"{r['vx']:.2f}", "friction": f"{r['friction']:g}", "seed": r["seed"],
               "fell": str(r["fell_at"] is not None).lower(),
               "fall_time_s": "" if r["fell_at"] is None else f"{r['fell_at']:.2f}",
               "mean_speed_mps": "" if r["speed"] is None else f"{r['speed']:.3f}",
               "implied_m": f"{r['implied']:.1f}", "true_m": "" if r["true"] is None else f"{r['true']:.2f}",
               "pass": str(r["pass"]).lower()}


if __name__ == "__main__":
    out = sorted(rows(sys.argv[1]), key=lambda r: (float(r["command_mps"]), -float(r["friction"]), r["seed"]))
    with open(sys.argv[2], "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(out)
    print(f"{len(out)} runs -> {sys.argv[2]}")
