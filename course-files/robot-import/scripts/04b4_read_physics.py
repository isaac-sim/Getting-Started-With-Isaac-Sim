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

# Script Editor snippet (Window > Script Editor): read back the physics the agent set on the open stage.
# Open work/microduck_03_physics.usd first. Prints one row per joint and the colliders that are still enabled.
import math

import omni.usd
from pxr import UsdPhysics

stage = omni.usd.get_context().get_stage()
print(f"{'joint':16} {'kp N·m/rad':>10} {'kd N·m·s/rad':>12} {'maxForce':>8} {'vel deg/s':>9}")
for prim in stage.Traverse():
    if not prim.IsA(UsdPhysics.RevoluteJoint):
        continue
    drive = UsdPhysics.DriveAPI(prim, "angular")
    kp = drive.GetStiffnessAttr().Get() or 0.0  # stored per degree
    kd = drive.GetDampingAttr().Get() or 0.0
    # Plain attribute reads, no PhysxSchema import: PhysX stores the limit in physxJoint:maxJointVelocity, Newton in
    # newton:velocityLimit (both deg/s). Read the PhysX one, then the Newton one.
    vel = next((a.Get() for n in ("physxJoint:maxJointVelocity", "newton:velocityLimit")
                if (a := prim.GetAttribute(n)) and a.HasAuthoredValue()), None)
    print(f"{prim.GetName():16} {kp * 180 / math.pi:10.3f} {kd * 180 / math.pi:12.3f} "
          f"{drive.GetMaxForceAttr().Get() or 0.0:8.2f} {vel if vel is not None else 'none':>9}")
enabled = [p.GetName() for p in stage.Traverse()
           if p.HasAPI(UsdPhysics.CollisionAPI) and UsdPhysics.CollisionAPI(p).GetCollisionEnabledAttr().Get() is not False]
print("colliders enabled:", ", ".join(enabled))
