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

# Package the validated duck as a SimReady asset, with the same steps as the Asset Transformer window.
# Run from your Isaac Sim folder: ./python.sh ~/microduck/robot-import/scripts/04b6_package_duck.py
# Reads work/microduck_04_validated.usd. Writes work/simready/microduck/ and leaves the input unchanged.
import json
import os
import sys

from isaacsim import SimulationApp

app = SimulationApp({"headless": True, "width": 256, "height": 256})

import numpy as np
import omni.kit.app
import omni.usd
from pxr import UsdGeom, UsdLux

extensions = omni.kit.app.get_app().get_extension_manager()
for name in ("isaacsim.robot.schema", "isaacsim.asset.transformer", "isaacsim.asset.transformer.rules"):
    extensions.set_extension_enabled_immediate(name, True)

import isaacsim.asset.transformer.rules as rules
from isaacsim.asset.transformer.manager import AssetTransformerManager
from isaacsim.asset.transformer.models import RuleProfile
from isaacsim.core.utils.viewports import set_camera_view
from omni.kit.viewport.utility import capture_viewport_to_file, get_active_viewport

SOURCE = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "work/microduck_04_validated.usd")
PACKAGE = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else "work/simready/microduck")
INTERFACE = "microduck.usda"  # RC.003: the root file is named after the package folder

# 1. The Isaac Sim Structure preset, with the Physics variant set to physx when the file opens.
preset = os.path.join(os.path.dirname(rules.__file__), "..", "..", "..", "..", "data", "isaacsim_structure.json")
settings = json.load(open(preset))
settings["interface_asset_name"] = INTERFACE
for rule in settings["rules"]:
    if rule["name"] == "Generate Interface":
        rule["params"]["default_variant_selections"] = {"Physics": "physx"}
        rule["params"]["clear_default_variant_sets"] = []
profile = RuleProfile.from_json(json.dumps(settings))
report = AssetTransformerManager().run(SOURCE, profile, package_root=PACKAGE)
for result in report.results:
    print("OK " if result.success else "ERR", result.rule.name, result.error or "")

# 2. The thumbnail. RC.004 looks for .thumbs/256x256/<root file>.png.
root = os.path.join(PACKAGE, INTERFACE)
thumb = os.path.join(PACKAGE, ".thumbs", "256x256", INTERFACE + ".png")
os.makedirs(os.path.dirname(thumb), exist_ok=True)
omni.usd.get_context().open_stage(root)
for _ in range(30):
    app.update()
stage = omni.usd.get_context().get_stage()
UsdLux.DomeLight.Define(stage, "/ThumbLight").CreateIntensityAttr(1000)
box = UsdGeom.BBoxCache(0, ["default", "render"]).ComputeWorldBound(stage.GetDefaultPrim()).ComputeAlignedRange()
center = (box.GetMin() + box.GetMax()) / 2
size = max(box.GetSize())
set_camera_view(
    eye=np.array([center[0] + size * 1.3, center[1] - size * 1.6, center[2] + size * 0.5]),
    target=np.array([center[0], center[1], center[2]]),
)
viewport = get_active_viewport()
viewport.resolution = (256, 256)
for _ in range(60):
    app.update()
capture_viewport_to_file(viewport, thumb)
for _ in range(60):
    app.update()
print("Wrote", root)
print("Wrote", thumb)
app.close()
