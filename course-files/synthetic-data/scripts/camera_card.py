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

"""Render a flat gray field with the sim camera's film grain, to measure the grain's sigma.

Run (Isaac Sim python):
  python camera_card.py --out ~/microduck/synthetic-data/card --grain 0 0.1 0.2 0.3 0.4 --light 10 100 1000

The scene is an empty stage lit by one dome light, so the camera sees an even gray field, like a gray
card filling the frame. --light sets the field's brightness. Writes card_L<light>_G<grain>.jpg. Measure with
  python sensor_profile.py meter card/*.jpg
The field has no texture, so the spread inside its central patch is the camera's noise.
"""
import argparse, os
ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--out", default=os.path.expanduser("~/microduck/synthetic-data/card"))
ap.add_argument("--grain", type=float, nargs="+", default=[0, 0.1, 0.2, 0.3, 0.4])
ap.add_argument("--light", type=float, nargs="+", default=[10, 100, 1000], help="dome light intensity")
ap.add_argument("--grain-size", type=float, default=1.0)
args, _ = ap.parse_known_args()

from isaacsim import SimulationApp
app = SimulationApp({"headless": True, "width": 640, "height": 360})
import numpy as np
import carb.settings, omni.usd, omni.kit.app
import omni.replicator.core as rep
from PIL import Image
from pxr import UsdGeom, UsdLux

os.makedirs(args.out, exist_ok=True)
omni.usd.get_context().new_stage()
stage = omni.usd.get_context().get_stage()
UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
dome = UsdLux.DomeLight.Define(stage, "/Dome")
cam = UsdGeom.Camera.Define(stage, "/Cam")      # same lens as the duck's head camera
cam.CreateHorizontalApertureAttr(20.955); cam.CreateVerticalApertureAttr(11.787); cam.CreateFocalLengthAttr(17.437)
rp = rep.create.render_product("/Cam", (640, 360))
rgb = rep.AnnotatorRegistry.get_annotator("rgb"); rgb.attach(rp)
st = carb.settings.get_settings()
for _ in range(20):
    omni.kit.app.get_app().update()
for lv in args.light:
    dome.CreateIntensityAttr(lv)
    for g in args.grain:
        st.set("/rtx/post/tvNoise/enabled", g > 0)
        st.set("/rtx/post/tvNoise/enableFilmGrain", True)
        st.set("/rtx/post/tvNoise/grainAmount", g)
        st.set("/rtx/post/tvNoise/grainSize", args.grain_size)
        for k in ("Scanlines", "Vignetting", "GhostFlickering", "RandomSplotches", "VerticalLines", "WaveDistortion", "ScrollBug", "VignettingFlickering"):
            st.set(f"/rtx/post/tvNoise/enable{k}", False)
        for _ in range(3):
            rep.orchestrator.step(rt_subframes=4, delta_time=0.0)
        img = np.asarray(rgb.get_data())[..., :3].astype(np.uint8)
        Image.fromarray(img).save(os.path.join(args.out, f"card_L{lv:g}_G{g:g}.jpg"), quality=95)
        print(f"[card] light {lv} grain {g} mean {img.mean():.1f}", flush=True)
app.close()
