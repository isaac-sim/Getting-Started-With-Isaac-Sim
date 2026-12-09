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

"""Build the command-range table for SIL 03 from the walk-speed CSV, as a Markdown table.

  python3 make_walk_table.py results/walk_speed_runs.csv ../../docs/_includes/tables/03-walk-speed.md

One row per (speed command, vel_delay). "Upright" counts walks that did not fall in 30 s.
"Median speed" is the median of the mean forward speed (after the first 5 s) over the upright walks.
"Within 30%" counts walks that stayed upright and whose mean speed was within 30% of the command.
The same CSV always gives the same bytes.
"""
import csv
import statistics
import sys
from collections import defaultdict

TOL = 0.30


def main(csv_path, out_path):
    groups = defaultdict(list)
    with open(csv_path, newline="") as f:
        for r in csv.DictReader(f):
            groups[(float(r["speed_mps"]), int(r["vel_delay"]))].append(r)
    lines = ["| Forward command (m/s) | `vel_delay` | Upright | Median speed (m/s) | Within 30% |",
             "| ---: | ---: | ---: | ---: | ---: |"]
    for (v, vd), rs in sorted(groups.items()):
        n = len(rs)
        up = [r for r in rs if r["fell"] == "false"]
        speeds = [float(r["mean_speed_mps"]) for r in up]
        ok = sum(abs(s - v) <= TOL * v for s in speeds)
        med = f"{statistics.median(speeds):.3f}" if speeds else "n/a"
        lines.append(f"| {v:.2f} | {vd} | {len(up)} of {n} | {med} | {ok} of {n} |")
    with open(out_path, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:3])
