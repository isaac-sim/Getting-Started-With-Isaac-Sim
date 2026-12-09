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

"""Build the two reference tables of SIL 06 from the friction CSV.

  python3 friction_tables.py results/friction_runs.csv ../../docs/_includes/tables

Writes into OUT_DIR:
  06-friction-output.md   the nine walks of the lesson loop, in the layout walk_results.py prints
  06-friction-table.md    one row per friction floor: seeds, how the walks ended, mean speed
  06-engine-table.md      the same floors in the second physics engine (rows only if the CSV has them)
No random numbers: the same CSV always gives the same bytes.
"""
import csv
import os
import statistics
import sys

LOOP_FLOORS = ("1.0", "0.4", "0.2")   # the floors the lesson's loop walks


def seeds_text(seeds):
    s = [str(x) for x in sorted(seeds)]
    return s[0] if len(s) == 1 else ", ".join(s[:-1]) + " and " + s[-1]


def load(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def output_block(rows):
    out = ["```{code-block} text", ":class: terminal-output", "", f"{'friction':>8}  {'seed':>4}  {'fell_at':>7}  {'speed (m/s)':>11}"]
    for fr in LOOP_FLOORS:
        for r in sorted((r for r in rows if r["engine"] == "physx" and r["friction"] == fr), key=lambda r: int(r["seed"])):
            fell = r["fall_time_s"] if r["fell"] == "true" else "None"
            out.append(f"{float(fr):8.1f}  {int(r['seed']):4d}  {fell:>7}  {float(r['mean_speed_mps']):11.3f}")
    out += ["```", ""]
    return "\n".join(out)


def table(rows, engine, note=None):
    by = {}
    for r in rows:
        if r["engine"] == engine:
            by.setdefault(r["friction"], []).append(r)
    out = ["| friction | seeds | falls | mean speed (m/s) |", "|---|---|---|---|"]
    for fr in sorted(by, key=lambda x: -float(x)):
        rs = by[fr]
        falls = [r for r in rs if r["fell"] == "true"]
        fall_txt = f"0 of {len(rs)}" if not falls else f"{len(falls)} of {len(rs)}: " + ", ".join(f"seed {r['seed']} at {float(r['fall_time_s']):.1f} s" for r in falls)
        speed = statistics.mean(float(r["mean_speed_mps"]) for r in rs if r["mean_speed_mps"])
        label = fr + (f" ({note[fr]})" if note and fr in note else "")
        out.append(f"| {label} | {seeds_text(int(r['seed']) for r in rs)} | {fall_txt} | {speed:.3f} |")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    rows = load(sys.argv[1])
    out_dir = sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    notes = {"1.3": "top of the training range", "0.5": "bottom of the training range"}
    # The PhysX friction table and the nine-walk loop output are no longer on the page (the envelope charts replaced them),
    # so only the Newton table is written. Pass --all to write the other two as well.
    if "--all" in sys.argv:
        with open(os.path.join(out_dir, "06-friction-output.md"), "w") as f:
            f.write(output_block(rows))
        with open(os.path.join(out_dir, "06-friction-table.md"), "w") as f:
            f.write(table(rows, "physx", notes))
    if any(r["engine"] == "newton" for r in rows):
        with open(os.path.join(out_dir, "06-engine-table.md"), "w") as f:
            f.write(table(rows, "newton"))
    print(f"tables from {len(rows)} runs -> {out_dir}")
