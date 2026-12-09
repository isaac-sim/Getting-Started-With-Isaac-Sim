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

"""Print one row per ball game (state = where ball_game was when the run ended) from delivery_check's JSON files, then a summary line.

  python3 sweep_table.py runs/gt_*.json

Each file is the check_out:= file of one run (duck_demo.launch.py), named <anything>_<seed>.json.
"""
import json
import re
import statistics
import sys

rows = []
for path in sys.argv[1:]:
    with open(path) as f:
        r = json.load(f)
    seed = int(re.search(r"_(\d+)\.json$", path).group(1))
    rows.append({"seed": seed, "reason": r["reason"], "sim_s": r["sim_s"], "fell_at": r["fell_at"],
                 "state": r["game"]["state"], "kicks": r["game"]["kicks"], "ball_to_person_m": r["ball_to_person_m"]})
rows.sort(key=lambda x: x["seed"])

cols = ["seed", "reason", "sim_s", "fell_at", "state", "kicks", "ball_to_person_m"]
W = {"seed": 4, "reason": 9, "sim_s": 6, "fell_at": 7, "state": 8, "kicks": 5, "ball_to_person_m": 16}
print("  ".join(f"{c:>{W[c]}}" for c in cols))
for x in rows:
    print("  ".join(f"{str(x[c]):>{W[c]}}" for c in cols))

ok = [x for x in rows if x["reason"] == "delivered"]
falls = sum(x["fell_at"] is not None for x in rows)
med = statistics.median(x["sim_s"] for x in ok) if ok else None
print(f"delivered {len(ok)}/{len(rows)}, falls {falls}, median sim_s of deliveries {med}")
