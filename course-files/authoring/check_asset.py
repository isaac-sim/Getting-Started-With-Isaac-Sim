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

"""Read back your own SimReady prop (Module Challenge: Make Your Own Thing SimReady).

Run it in Isaac Sim's Script Editor (Window > Script Editor, File > Open this file, Run) with the playroom open,
for example authoring-01b-start.usda. Set the four values below first. It adds your asset to the open scene
for a drop test and prints what it reads. It doesn't save anything and it doesn't give a pass mark: you judge
each line against the note beside it.
"""
import asyncio
import math
import os

import omni.kit.app
import omni.timeline
import omni.usd
from isaacsim.core.experimental.prims import RigidPrim
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdSemantics

ASSET = os.path.expanduser("~/microduck/authoring/assets/soda_can/soda_can.usda")
MEASURED_SIZE_M = (0.066, 0.066, 0.123)  # x, y, z of the asset, from your ruler
MEASURED_MASS_KG = 0.384                 # from your scale, or a reference with its source
CLASS_NAME = "can"                       # the class your asset should carry
DROP_FROM_M = 0.2
PLAY_SECONDS = 3.0


def rigid_bodies(prim):
    return [p for p in Usd.PrimRange(prim) if p.HasAPI(UsdPhysics.RigidBodyAPI)]


def read_file():
    """File checks: units, up axis, default prim, size, lowest point, labels."""
    layer = Usd.Stage.Open(ASSET)
    root = layer.GetDefaultPrim()
    print("FILE %s" % ASSET)
    print("  default prim:    %s   (expect your root prim)" % (root.GetPath() if root else None))
    print("  meters per unit: %s   (expect 1.0)" % UsdGeom.GetStageMetersPerUnit(layer))
    print("  up axis:         %s   (expect Z)" % UsdGeom.GetStageUpAxis(layer))
    box = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ["default"]).ComputeWorldBound(root).ComputeAlignedRange()
    size = box.GetSize()
    for axis, got, want in zip("xyz", size, MEASURED_SIZE_M):
        print("  size %s:          %.4f m vs measured %.4f m  (%+.1f %%)" % (axis, got, want, 100.0 * (got - want) / want))
    print("  lowest point:    z = %.4f m   (expect 0 for a prop that sits on the floor)" % (box.GetMin()[2] + 0.0))
    labels = {}
    for prim in Usd.PrimRange(root):
        for name in ("class", "wikidata_qcode"):
            api = UsdSemantics.LabelsAPI(prim, name)
            attr = api.GetLabelsAttr() if api else None
            if attr and attr.Get():
                labels[name] = (str(prim.GetPath()), list(attr.Get()))
    print("  labels:          %s   (expect class: %s)" % (labels or "none", CLASS_NAME))
    return max(0.0, -box.GetMin()[2])


async def drop_test(rest_z):
    stage = omni.usd.get_context().get_stage()
    app = omni.kit.app.get_app()
    timeline = omni.timeline.get_timeline_interface()
    timeline.stop()
    test = stage.DefinePrim("/World/DropTest", "Xform")
    test.GetReferences().ClearReferences()
    test.GetReferences().AddReference(ASSET)
    xf = UsdGeom.Xformable(test)
    xf.ClearXformOpOrder()
    xf.AddTranslateOp().Set(Gf.Vec3d(-1.5, 0.0, DROP_FROM_M))
    for _ in range(10):
        await app.next_update_async()
    bodies = rigid_bodies(test)
    print("DROP TEST from %.2f m onto the playroom floor" % DROP_FROM_M)
    if not bodies:
        print("  no rigid body found under your asset: nothing will fall")
        return
    path = str(bodies[0].GetPath())
    body = RigidPrim(path)
    print("  runtime mass:    %.4f kg vs weighed %.4f kg  (%+.1f %%)" % (
        float(body.get_masses().numpy().flatten()[0]), MEASURED_MASS_KG,
        100.0 * (float(body.get_masses().numpy().flatten()[0]) - MEASURED_MASS_KG) / MEASURED_MASS_KG))
    timeline.play()
    track = []
    for _ in range(int(PLAY_SECONDS * 60)):
        await app.next_update_async()
        pos, rot = body.get_world_poses()
        track.append((float(pos.numpy()[0][2]), rot.numpy()[0].tolist()))
    timeline.stop()
    final_z, q = track[-1]
    moving = [i for i in range(1, len(track)) if abs(track[i][0] - track[i - 1][0]) > 0.0005]
    settled_at = (moving[-1] + 1) / 60.0 if moving else 0.0
    w, x, y, z = q
    tilt = math.degrees(math.acos(max(-1.0, min(1.0, 1 - 2 * (x * x + y * y)))))
    print("  settled after:   %.2f s   (expect under %.0f s)" % (settled_at, PLAY_SECONDS))
    print("  resting height:  z = %.4f m vs expected %.4f m  (%+.1f cm)" % (final_z, rest_z, 100.0 * (final_z - rest_z)))
    print("  tilt from up:    %.1f deg   (0 if it stands, 90 if it lies on its side)" % tilt)
    print("  lowest z during the drop: %.4f m   (expect not below %.4f m, or it sank)" % (min(t[0] for t in track), rest_z))


async def run():
    rest_z = read_file()
    await drop_test(rest_z)
    print("CHECK DONE")


asyncio.ensure_future(run())
