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

# Module Challenge: drive an imported robot's joints to targets and report how close they get.
# Press Play first, then open this in Window > Script Editor (File > Open) and press Run (Ctrl+Enter).
# Edit TARGETS (degrees) to match your robot's joint names. The script writes each drive target,
# waits two seconds of simulation, then prints target, actual angle and error for every joint.
import asyncio

import numpy as np
import omni.kit.app
import omni.timeline
import omni.usd
from isaacsim.core.experimental.prims import Articulation
from pxr import Usd, UsdPhysics

TARGETS = {"shoulder_pan": 30, "shoulder_lift": -30, "elbow_flex": 45, "wrist_flex": 30, "wrist_roll": 45, "gripper": 30}
GOOD_FIT = 3.0  # degrees: a drive this close is holding its target

timeline = omni.timeline.get_timeline_interface()
if not timeline.is_playing():
    raise RuntimeError("Press Play first: the drives only move the joints while the simulation runs.")
stage = omni.usd.get_context().get_stage()
robot = stage.GetDefaultPrim()
joints = {p.GetName(): p for p in Usd.PrimRange(robot, Usd.TraverseInstanceProxies()) if p.IsA(UsdPhysics.RevoluteJoint)}
missing = sorted(set(TARGETS) - set(joints))
if missing:
    raise RuntimeError(f"No joints named {missing}. Joints on this robot: {sorted(joints)}")
root = [p for p in Usd.PrimRange(robot, Usd.TraverseInstanceProxies()) if p.HasAPI(UsdPhysics.ArticulationRootAPI)][0]
arm = Articulation(root.GetPath().pathString)
for name, deg in TARGETS.items():
    joints[name].GetAttribute("drive:angular:physics:targetPosition").Set(float(deg))


async def report(seconds=2.0):
    t_end = timeline.get_current_time() + seconds
    while timeline.get_current_time() < t_end:
        await omni.kit.app.get_app().next_update_async()
    actual = dict(zip(arm.dof_names, np.degrees(arm.get_dof_positions().numpy()[0])))
    worst = 0.0
    for name, deg in TARGETS.items():
        error = abs(actual[name] - deg)
        worst = max(worst, error)
        print(f"{name:16s} target {deg:7.1f}  actual {actual[name]:7.1f}  error {error:5.2f} deg")
    print(f"largest error {worst:.2f} deg ({'within' if worst <= GOOD_FIT else 'outside'} {GOOD_FIT} deg; if outside, look at the drive gains and torque limit)")


asyncio.ensure_future(report())
