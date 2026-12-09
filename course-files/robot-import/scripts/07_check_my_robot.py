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

# Module Challenge: check an imported robot. Open the robot's USD first (File > Open), then open this in
# Window > Script Editor and press Run (Ctrl+Enter). It selects the physx variant, then prints the joints,
# the mass, the colliders on each link and what holds the base. Set SOURCE_URDF to compare the joints
# with the maker's URDF. Set DRIVE to give every joint a position drive.
import math
import xml.etree.ElementTree as ET

import omni.usd
from pxr import Usd, UsdPhysics

SOURCE_URDF = None  # e.g. "~/SO-ARM100/Simulation/SO101/so101_new_calib.urdf"
DRIVE = None  # (stiffness N*m/rad, damping N*m*s/rad, max torque N*m), or None to leave the drives alone

stage = omni.usd.get_context().get_stage()
robot = stage.GetDefaultPrim()
variants = robot.GetVariantSets()
if "Physics" in variants.GetNames():
    variants.GetVariantSet("Physics").SetVariantSelection("physx")
prims = list(Usd.PrimRange(robot, Usd.TraverseInstanceProxies()))

joints = [p for p in prims if p.IsA(UsdPhysics.RevoluteJoint) or p.IsA(UsdPhysics.PrismaticJoint)]
if DRIVE:
    kp, kd, force = DRIVE
    for j in joints:
        j.GetAttribute("drive:angular:physics:stiffness").Set(kp * math.pi / 180)  # stored per degree
        j.GetAttribute("drive:angular:physics:damping").Set(kd * math.pi / 180)
        j.GetAttribute("drive:angular:physics:maxForce").Set(force)
print(f"joints: {len(joints)}")
usd_joints = {}
for j in joints:
    axis = j.GetAttribute("physics:axis").Get()
    lo, hi = j.GetAttribute("physics:lowerLimit").Get(), j.GetAttribute("physics:upperLimit").Get()
    usd_joints[j.GetName()] = (axis, lo, hi)
    print(f"  {j.GetName():18s} axis {axis}  {lo:8.2f} to {hi:8.2f} deg")

if SOURCE_URDF:
    src = {}
    for j in ET.parse(SOURCE_URDF).getroot().findall("joint"):
        if j.get("type") in ("revolute", "continuous", "prismatic"):
            xyz = [float(v) for v in (j.find("axis").get("xyz") if j.find("axis") is not None else "1 0 0").split()]
            lim = j.find("limit")
            lo, hi = (float(lim.get("lower", 0)), float(lim.get("upper", 0))) if lim is not None else (0, 0)
            src[j.get("name")] = ("XYZ"[max(range(3), key=lambda i: abs(xyz[i]))], math.degrees(lo), math.degrees(hi))
    print(f"source URDF: {len(src)} joints, names match: {set(src) == set(usd_joints)}")
    for name, (axis, lo, hi) in src.items():
        got = usd_joints.get(name)
        ok = got is not None and got[0] == axis and abs(got[1] - lo) < 0.05 and abs(got[2] - hi) < 0.05
        print(f"  {name:18s} {'match' if ok else 'DIFFERS: source ' + str((axis, round(lo, 2), round(hi, 2))) + ', stage ' + str(got)}")

bodies = [p for p in prims if p.HasAPI(UsdPhysics.RigidBodyAPI)]
mass = sum(UsdPhysics.MassAPI(b).GetMassAttr().Get() or 0.0 for b in bodies)
print(f"rigid bodies: {len(bodies)}  total mass: {mass:.3f} kg")


def link_of(prim):
    while prim and not prim.HasAPI(UsdPhysics.RigidBodyAPI):
        prim = prim.GetParent()
    return prim.GetName() if prim else None


count = {b.GetName(): 0 for b in bodies}
for p in prims:
    if p.HasAPI(UsdPhysics.CollisionAPI) and link_of(p) in count:
        count[link_of(p)] += 1
print("colliders per link:", ", ".join(f"{n} {c}" for n, c in count.items()))
print("links with no collider:", [n for n, c in count.items() if c == 0] or "none")

body_paths = {b.GetPath() for b in bodies}
for p in prims:
    if p.IsA(UsdPhysics.FixedJoint):
        b0, b1 = (UsdPhysics.Joint(p).GetBody0Rel().GetTargets(), UsdPhysics.Joint(p).GetBody1Rel().GetTargets())
        to_world = not b0 or not b1 or b0[0] not in body_paths or b1[0] not in body_paths
        print(f"fixed joint {p.GetName()}: {[str(t) for t in b0]} -> {[str(t) for t in b1]}  {'(holds a link to the world)' if to_world else ''}")
print("articulation root:", [str(p.GetPath()) for p in prims if p.HasAPI(UsdPhysics.ArticulationRootAPI)])
