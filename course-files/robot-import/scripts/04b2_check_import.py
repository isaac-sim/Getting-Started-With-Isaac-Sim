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

# Script Editor snippet (Window > Script Editor): check the agent's import on the open stage.
# Open work/microduck_01_import.usd first. Prints the facts the 04b2 check and the 04b5 table ask for.
import omni.usd
from pxr import UsdGeom, UsdPhysics

stage = omni.usd.get_context().get_stage()
prims = list(stage.Traverse())
roots = [p.GetPath() for p in prims if p.HasAPI(UsdPhysics.ArticulationRootAPI)]
bodies = [p for p in prims if p.HasAPI(UsdPhysics.RigidBodyAPI)]
mass = sum(UsdPhysics.MassAPI(p).GetMassAttr().Get() or 0.0 for p in bodies)
fixed = [p.GetPath() for p in prims if p.IsA(UsdPhysics.FixedJoint)]
print("up axis:", UsdGeom.GetStageUpAxis(stage), "| meters per unit:", UsdGeom.GetStageMetersPerUnit(stage))
print("articulation roots:", [str(r) for r in roots])
print("fixed joints:", [str(f) for f in fixed] or "none (floating base)")
print("rigid bodies:", len(bodies), "| total mass (kg):", round(mass, 3))
joints = [p for p in prims if p.IsA(UsdPhysics.RevoluteJoint)]
print("revolute joints:", len(joints))
for j in joints:
    lo, hi = j.GetAttribute("physics:lowerLimit").Get(), j.GetAttribute("physics:upperLimit").Get()
    print(f"  {j.GetName():16} {lo:7.1f} {hi:7.1f} deg")
robot = stage.GetDefaultPrim().GetPath()
print("cameras on the duck:", [str(p.GetPath()) for p in prims if p.IsA(UsdGeom.Camera) and p.GetPath().HasPrefix(robot)] or "none")
