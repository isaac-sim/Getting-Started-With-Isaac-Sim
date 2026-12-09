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

# Camera and IMUs: mount the head camera and the two IMUs on a duck that has only the marker spheres
# (a hand-built URDF import or the agentic import). Ducks from build_my_microduck.py already carry them; running this on one changes nothing.
# Open in Window > Script Editor (File > Open) and press Run (Ctrl+Enter), with the timeline stopped.
#
# Each sensor goes under its marker, with no offset of its own, so it takes the marker's pose and moves
# with the marker's link:
#   head_camera/Camera   62 degree horizontal field of view, 16:9 (a stand-in for the real camera module)
#   imu/Imu              trunk IMU
#   head_imu/Imu         head IMU
import omni.usd
from pxr import Gf, Usd, UsdGeom

DUCK = "/World/Duck"

stage = omni.usd.get_context().get_stage()
markers = {}
for prim in Usd.PrimRange(stage.GetPrimAtPath(DUCK)):
    if prim.GetName() in ("head_camera", "imu", "head_imu") and prim.GetName() not in markers:
        markers[prim.GetName()] = prim
missing = sorted({"head_camera", "imu", "head_imu"} - set(markers))
if missing:
    raise RuntimeError(f"No marker prims {missing} under {DUCK}. Is your duck at {DUCK}?")

cam_path = markers["head_camera"].GetPath().AppendChild("Camera")
if not stage.GetPrimAtPath(cam_path):
    cam = UsdGeom.Camera.Define(stage, cam_path)
    cam.CreateFocalLengthAttr(17.437)  # with the 20.955 mm aperture: 2 * atan(20.955 / 2 / 17.437) = 62 degrees
    cam.CreateHorizontalApertureAttr(20.955)
    cam.CreateVerticalApertureAttr(11.787)  # 16:9, for a 1280 x 720 image
    cam.CreateClippingRangeAttr(Gf.Vec2f(0.01, 50))
    # A USD camera looks down its -Z axis with +Y up. This turns it to look along the marker's +X
    # (the duck's forward) with +Z up.
    cam.AddOrientOp().Set(Gf.Quatf(-0.5, -0.5, 0.5, 0.5))
print("Camera:", cam_path)

for name in ("imu", "head_imu"):
    imu_path = markers[name].GetPath().AppendChild("Imu")
    if not stage.GetPrimAtPath(imu_path):
        stage.DefinePrim(imu_path, "IsaacImuSensor")
    print("IMU:   ", imu_path)
