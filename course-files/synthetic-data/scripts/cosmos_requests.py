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

"""Write the four Cosmos Transfer request files for lesson O3 (run on the GPU machine).

Run (Cosmos Framework venv active):
  python cosmos_requests.py --framework ~/cosmos-framework --root ~/o3

ROOT/in must hold rgb.mp4, depth.mp4 and seg.mp4 (the clip from cosmos_clip.py). Writes ROOT/requests/<run>.json:
  edge_dusk, depth_dusk, seg_dusk (control video + the dusk prompt) and edge_midday (edge control + the midday prompt).
Every request is 121 frames at 30 fps, 16:9, seed 2025, on top of the model's sample_args.json.
"""
import argparse, json, os

ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--framework", default="~/cosmos-framework")
ap.add_argument("--root", default="~/o3")
args = ap.parse_args()
fw, root = os.path.expanduser(args.framework), os.path.expanduser(args.root)
sample = os.path.join(fw, ".agents/skills/cosmos3-nano-sim-transfer/inference/assets/sample_args.json")
base = json.load(open(sample))

DUSK = ("A child's playroom at dusk. Low, warm lamp light and a deep blue evening glow from the window fall across a "
        "polished wooden floor with a woven rug. A person in dark jeans and gray sneakers stands still near the back wall. "
        "A large blue rubber ball sits on the floor near the person, and a small orange ball rolls across the floor in front of the camera. "
        "The camera is low to the floor and moves slowly forward. Soft shadows, realistic materials, shallow depth of field.")
MIDDAY = ("A bright modern kindergarten classroom at midday, with white walls, pale beech wood flooring and sunlight coming through tall windows. "
          "A person in dark jeans and gray sneakers stands still near the back wall. A large blue rubber ball rests on the floor near them, and a small "
          "orange ball rolls across the floor in front of the camera. The camera is low to the floor and moves slowly forward. Sharp, realistic, natural colors.")
runs = {"edge_dusk": ("edge", DUSK), "depth_dusk": ("depth", DUSK), "seg_dusk": ("seg", DUSK), "edge_midday": ("edge", MIDDAY)}

os.makedirs(os.path.join(root, "requests"), exist_ok=True)
for name, (control, prompt) in runs.items():
    r = {**base, "name": name, "model_mode": "video2video", "prompt": prompt, "fps": 30.0, "num_frames": 121,
         "num_video_frames_per_chunk": 121, "max_frames": 121, "aspect_ratio": "16,9", "seed": 2025}
    if control == "edge":
        r.update(vision_path=os.path.join(root, "in/rgb.mp4"), edge={"preset_edge_threshold": "medium"})
    else:
        r[control] = {"control_path": os.path.join(root, f"in/{'depth' if control == 'depth' else 'seg'}.mp4")}
    path = os.path.join(root, "requests", f"{name}.json")
    json.dump(r, open(path, "w"), indent=2)
    print("wrote", path)
