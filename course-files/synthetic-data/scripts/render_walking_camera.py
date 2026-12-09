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

"""Render the walking-camera set: head-camera frames at the duck's walking pose, with ground truth.

Run from the Isaac Sim folder (a few minutes):
  ./python.sh ~/microduck/synthetic-data/scripts/render_walking_camera.py

It writes ~/microduck/synthetic-data/datasets/walking_camera/ (images/, annotations.json, meta.jsonl),
the layout offline_check and person_clipped read. The seed is fixed, so every run gives the same frames.
"""
import argparse, json, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.expanduser("~/microduck/synthetic-data/datasets")
ap = argparse.ArgumentParser()
ap.add_argument("--n", type=int, default=300, help="number of frames")
ap.add_argument("--out", default=os.path.join(DATA, "walking_camera"))
ap.add_argument("--scene", default=os.path.expanduser("~/microduck/synthetic-data/playroom_sdg.usda"))
args, _ = ap.parse_known_args()  # Isaac Sim adds its own flags

# The walking head: height 0.23-0.25 m and pitch -14 to 0 degrees, measured while the duck walks.
ranges = json.load(open(os.path.join(HERE, "ranges.json")))
ranges["camera"].update(height_m=[0.23, 0.25], pitch_deg=[-14, 0], roll_deg=[-3, 8])
run = args.out + "_raw"
os.makedirs(run + "_ranges", exist_ok=True)
json.dump(ranges, open(os.path.join(run + "_ranges", "walking.json"), "w"))

# Same scene, randomizers and writer as generate.py; only the size, the ranges and --meta change.
subprocess.run([sys.executable, os.path.join(HERE, "generate.py"), "--scene", args.scene, "--seed", "41", "--n", str(args.n),
                "--min-balls", "1", "--size", "1280", "720", "--meta", "--out", run,
                "--ranges", os.path.join(run + "_ranges", "walking.json")], check=True)
subprocess.run([sys.executable, os.path.join(HERE, "to_coco.py"), run, "--out", args.out], check=True)
shutil.rmtree(run), shutil.rmtree(run + "_ranges")
print(f"[walking_camera] wrote {args.n} frames to {args.out}")
