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

"""Print how each walk test ended: the floor friction, the seed, when the duck fell (None = stayed upright) and its average forward speed.

  python3 walk_results.py runs/f0.4_s1/result.json
  python3 walk_results.py runs/f*_s*/result.json

Each file is the result.json that `sim_demo.py --walk-test --out DIR` writes into DIR.
"""
import json
import sys

rows = []
for path in sys.argv[1:]:
    with open(path) as f:
        r = json.load(f)
    rows.append((-r["friction"], r["seed"], r["fell_at"], r["mean_body_vx_after_5s"]))

print(f"{'friction':>8}  {'seed':>4}  {'fell_at':>7}  {'speed (m/s)':>11}")
for neg_friction, seed, fell_at, speed in sorted(rows, key=lambda x: x[:2]):
    print(f"{-neg_friction:8.1f}  {seed:4d}  {str(fell_at):>7}  {speed:11.3f}")
