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

"""Check the Microduck playroom (Assembling the Playroom).

Run it in Isaac Sim's Script Editor with the playroom open (Window > Script Editor, File > Open
this file, Run). It doesn't save anything. It checks:

1. Every prim the next modules load by path is there.
2. On Play, the 12 cm ball rests at z = 0.06 (its radius) in front of the duck.
3. Every toy with a rigid body settles within 2 cm of where it was placed, and nothing falls
   through the floor.

The duck is not checked: without its walking policy it can't stand.
Results are printed in the Script Editor's output and as PASS / FAIL lines.
"""
import asyncio

import omni.kit.app
import omni.timeline
import omni.usd
from isaacsim.core.experimental.prims import RigidPrim
from pxr import Gf, Usd, UsdGeom, UsdPhysics

HEADCAM = "/World/Duck/Geometry/trunk_base/neck/neck_pitch/yaw_roll_motion/jaw_soft/head_camera/Camera"
REQUIRED = [
    "/World/PhysicsScene", "/World/Floor", "/World/Duck", HEADCAM, "/World/Ball120",
    "/World/Person", "/World/Person/Collider", "/World/Toys", "/World/Looks/playroom_floor",
    "/World/Looks/floor_slick", "/World/Room",
]
SETTLE_TOLERANCE_M = 0.02
PLAY_SECONDS = 2.0


def world_pos(stage, path):
    m = UsdGeom.Xformable(stage.GetPrimAtPath(path)).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
    return m.ExtractTranslation()


def sim_pos(path):
    """Where the physics engine has the body now (the USD transform may not update during Play)."""
    # RigidPrim reads the body through the physics tensor view, so this works on any physics backend
    return Gf.Vec3d(*RigidPrim(path).get_world_poses()[0].numpy()[0].tolist())


def rigid_bodies(prim):
    return [str(p.GetPath()) for p in Usd.PrimRange(prim) if p.HasAPI(UsdPhysics.RigidBodyAPI)]


async def run():
    stage = omni.usd.get_context().get_stage()
    app = omni.kit.app.get_app()
    timeline = omni.timeline.get_timeline_interface()
    ok = True

    missing = [p for p in REQUIRED if not stage.GetPrimAtPath(p).IsValid()]
    print("PASS prims present" if not missing else "FAIL missing prims: %s" % missing)
    ok &= not missing
    if missing:
        return

    toys = {}
    for toy in stage.GetPrimAtPath("/World/Toys").GetChildren():
        bodies = rigid_bodies(toy)
        if bodies:
            toys[bodies[0]] = world_pos(stage, bodies[0])
    n_toys = len(stage.GetPrimAtPath("/World/Toys").GetChildren())
    print("toys under /World/Toys: %d (%d with a rigid body)" % (n_toys, len(toys)))
    if n_toys == 0:
        print("FAIL no toys under /World/Toys: is toys_layout.usda (or your my_toys.usda) next to the playroom?")
        ok = False

    timeline.play()
    for _ in range(int(PLAY_SECONDS * 60)):  # about 2 s of simulation at 60 updates per second
        await app.next_update_async()
    timeline.pause()

    ball = sim_pos("/World/Ball120")
    ball_ok = abs(ball[2] - 0.06) < 0.005
    print("%s ball at (%.3f, %.3f, %.3f), expected z 0.060" % ("PASS" if ball_ok else "FAIL", ball[0], ball[1], ball[2]))
    ok &= ball_ok

    for body, before in toys.items():
        after = sim_pos(body)
        if after is None:
            continue
        moved = (after - before).GetLength()
        good = moved < SETTLE_TOLERANCE_M and after[2] > -0.05
        if not good:
            print("FAIL %s moved %.3f m, now at z %.3f" % (body, moved, after[2]))
        ok &= good
    print("PASS all toys settled within %.0f cm" % (SETTLE_TOLERANCE_M * 100) if ok else "FAIL see the lines above")
    timeline.stop()
    print("PLAYROOM CHECK: %s" % ("PASS" if ok else "FAIL"))


asyncio.ensure_future(run())
