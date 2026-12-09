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

"""Print what a run's randomizers actually drew, and flag ranges they never reached.

  python3 stats.py ~/microduck/synthetic-data/datasets/seeded_100
  python3 stats.py ~/microduck/synthetic-data/datasets/lamp_bug --ranges ~/microduck/synthetic-data/scripts/ranges_lamp_bug.json

Reads params.jsonl (one line per frame, written by generate.py). No Isaac Sim needed.
For every number: min, max, mean and how much of its configured range the frames covered.
For every on/off or named choice: how often each value came up.
FLAG lines are the ones to read first: a number that covered less than half its range,
a choice that never came up, or a switch that was always the same.
"""
import argparse, json, os
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("run", help="run folder with params.jsonl")
ap.add_argument("--ranges", default=None, help="ranges file the run used (default: ranges.json next to this script)")
ap.add_argument("--min-cover", type=float, default=0.5, help="flag numbers covering less than this share of their range")
args = ap.parse_args()

rows = [json.loads(l) for l in open(os.path.join(os.path.expanduser(args.run), "params.jsonl"))]
R = json.load(open(os.path.expanduser(args.ranges or os.path.join(HERE, "ranges.json"))))
mode = rows[0]["lighting"]["mode"]
L = R["lighting"][mode]

# Each number the randomizers draw, and the range it was configured to cover.
NUMBERS = {
    "camera.height_m": ("camera", "height_m", R["camera"]["height_m"]),
    "camera.pitch_deg": ("camera", "pitch_deg", R["camera"]["pitch_deg"]),
    "camera.roll_deg": ("camera", "roll_deg", R["camera"]["roll_deg"]),
    "camera.x": ("camera", "x", R["camera"]["spot_m"]),
    "camera.y": ("camera", "y", R["camera"]["spot_m"]),
    "camera.yaw_deg": ("camera", "yaw_deg", [-180, 180]),
    "balls.count": ("balls", "count", [min(R["balls"]["count"]), max(R["balls"]["count"])]),
    "ball.distance_m": ("ball", "distance_m", R["balls"]["distance_m"]),
    "ball.diameter_mm (spheres)": ("sphere", "diameter_mm", R["balls"]["diameter_mm"]),
    "toys.count": ("toys", "count", R["toys"]["count"]),
    "person.distance_m": ("person", "distance_m", R["person"]["distance_m"]),
    "lighting.dome_intensity": ("lighting", "dome_intensity", L["dome_intensity"]),
    "lighting.dome_kelvin": ("lighting", "dome_kelvin", L["dome_kelvin"]),
    "lighting.sun_intensity": ("lighting", "sun_intensity", L["sun_intensity"]),
    "lighting.sun_kelvin": ("lighting", "sun_kelvin", L["sun_kelvin"]),
    "lighting.sun_tilt_deg": ("lighting", "sun_tilt_deg", L["sun_tilt_deg"]),
    "lighting.lamp_intensity": ("lighting", "lamp_intensity", L["lamp_intensity"]),
    "lighting.lamp_kelvin": ("lighting", "lamp_kelvin", L["lamp_kelvin"]),
}
# Each switch or named choice, and every value it can take.
CHOICES = {
    "ball.type": ("ball", "type", ["sphere"] + list(R["balls"]["simready_diameter_mm"])),
    "ball.color (spheres)": ("sphere", "colour", list(R["balls"]["colours"])),
    "person.present": ("person", "present", [True, False]),
    "floor.material": ("floor", "material", R["floor"]["materials"]),
    "floor.play_mat": ("floor", "play_mat", [True, False]),
    "floor.wall": ("floor", "wall", list(R["floor"].get("wall_colours", {}))),
    "toys.lookalike": ("lookalike", None, list(R["toys"].get("lookalikes", ["WoodBall", "RingRed", "RingYellow"]))),
    "lighting.sun_on": ("lighting", "sun_on", [True, False]),
    "lighting.lamp_on": ("lighting", "lamp_on", [True, False]),
}


def values(group, key):
    """Every value of one parameter across the run (balls are listed per ball, not per frame)."""
    out = []
    for r in rows:
        if group == "lookalike":
            out += r["toys"].get("lookalikes", [])
        elif group in ("ball", "sphere"):
            out += [b[key] for b in r["balls"]["list"] if key in b and (group == "ball" or b["type"] == "sphere")]
        elif key in r[group]:
            out.append(r[group][key])
    return out


flags = []
print(f"{len(rows)} frames, lighting mode '{mode}'\n")
print(f"{'parameter':28s} {'n':>5s} {'min':>9s} {'max':>9s} {'mean':>9s}   configured     covered")
for name, (group, key, (lo, hi)) in NUMBERS.items():
    v = values(group, key)
    if not v:
        print(f"{name:28s} {0:5d} {'-':>9s} {'-':>9s} {'-':>9s}   [{lo:g}, {hi:g}]")
        if hi > lo:
            flags.append(f"{name}: never drawn (configured {lo:g} to {hi:g})")
        continue
    cover = (max(v) - min(v)) / (hi - lo) if hi > lo else 1.0
    print(f"{name:28s} {len(v):5d} {min(v):9.3g} {max(v):9.3g} {sum(v) / len(v):9.3g}   [{lo:g}, {hi:g}]  {cover:6.0%}")
    if hi > lo and cover < args.min_cover:
        flags.append(f"{name}: covered {cover:.0%} of its range ({min(v):.3g} to {max(v):.3g} of {lo:g} to {hi:g})")
    if min(v) < lo - 1e-6 or max(v) > hi + 1e-6:
        flags.append(f"{name}: outside its range ({min(v):.3g} to {max(v):.3g}, configured {lo:g} to {hi:g})")
print()
for name, (group, key, options) in CHOICES.items():
    c = Counter(values(group, key))
    n = sum(c.values())
    print(f"{name:28s} " + ", ".join(f"{o}: {c[o]}" for o in options))
    for o in options:
        if n and c[o] == 0:
            flags.append(f"{name}: '{o}' never came up in {n} draws")
print()
if flags:
    for f in flags:
        print("FLAG", f)
else:
    print("No flags: every number covered at least "
          f"{args.min_cover:.0%} of its range and every choice came up.")
