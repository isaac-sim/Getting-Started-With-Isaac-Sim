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

"""Sort the ball-position errors of ball games into three kinds, one row per game.

  python3 trace_losses.py runs/det_*.json

Each file is the check_out:= file of one run (duck_demo.launch.py), named <anything>_<seed>.json. For every
/ball_estimate the run compared the estimate with the true ball, so the file holds the error, the range from the camera
and the time. We count the estimates that were more than 0.5 m off and ask where the duck was looking:

  wrong ball   the estimate was 0.5 m or more from the duck, so the detector boxed another ball (or a look-alike)
  close        the estimate was under 0.5 m from the duck: the ball is under the head, partly out of frame
  search_s     seconds the game spent turning to look because it had no ball estimate (a missed ball)
"""
import json
import re
import sys

BAD = 0.5      # m: an estimate this far from the true ball is wrong
NEAR = 0.5     # m: closer than this the ball is under the camera, mostly out of frame

print(f"{'seed':>4}  {'reason':>9}  {'ball est':>8}  {'wrong ball':>10}  {'close':>5}  {'search_s':>8}")
tot = [0, 0, 0, 0]
for path in sorted(sys.argv[1:], key=lambda p: int(re.search(r"_(\d+)\.json$", p).group(1))):
    with open(path) as f:
        r = json.load(f)
    seed = int(re.search(r"_(\d+)\.json$", path).group(1))
    est = r["estimates"]["ball"]
    bad = [e for e in est if e["err"] > BAD]
    wrong = sum(e["range"] >= NEAR for e in bad)
    close = len(bad) - wrong
    search = r["game"].get("search_s") or 0.0
    print(f"{seed:>4}  {r['reason']:>9}  {len(est):>8}  {wrong:>10}  {close:>5}  {search:>8.1f}")
    for i, v in enumerate((len(est), wrong, close, search)):
        tot[i] += v
print(f"total  ball estimates {tot[0]}, wrong ball {tot[1]}, close {tot[2]}, search {tot[3]:.1f} s")

