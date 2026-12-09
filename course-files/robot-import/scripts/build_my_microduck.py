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

"""Rebuild your own Microduck in one go: the whole URDF import, headless.

microduck.urdf (../urdf/) + the duck's meshes -> URDF importer -> my_microduck.usda, the file every later
lesson starts from. Use it if you skipped the URDF import, or to get a clean copy.

From your Isaac Sim folder:
    ./python.sh /path/to/build_my_microduck.py                  # writes into ~/microduck/robot-import
    ./python.sh /path/to/build_my_microduck.py --home ~/duck # somewhere else

It overwrites my_microduck.usda, urdf/ and microduck/ in --home. The meshes and the imported USD hold Pollen Robotics'
geometry, shared under Apache 2.0 (see urdf/meshes/LICENSE and urdf/meshes/NOTICE).

Writes:
  <home>/urdf/microduck.urdf, meshes/          the URDF and its shapes (lesson: Import the Duck URDF)
  <home>/microduck/microduck.usda (+ payloads) importer output, untouched (Base Type Mobile, Collision From Visuals off)
  <home>/duck_colors.usda                      the Microduck's cream-and-orange colors: materials and bindings only, no geometry or physics
  <home>/my_microduck.usda                     your layer: references the import with Physics=physx, plus
  1. neck_pitch drive: stiffness 0.009676 and damping 0.000925 per degree, armature 0.0018. The importer
     writes these onto the body that shares the joint's name, so the lesson types them into the joint
     (lesson: Drive and Test Your Duck). The other 13 joints get them from the URDF.
  2. joint friction 0.0048 N m on all 14 joints (PhysX's physxJoint:jointFriction; the importer only
     fills in Newton's copy). The lesson sets it in the Property panel with all 14 joints selected.
  3. head camera: Camera at jaw_soft/head_camera/Camera, 62 deg HFOV, 1280x720 (a stand-in). The prim is set
     invisible so the viewport doesn't draw its frustum as a white slab; the camera still renders.
  4. IMUs: IsaacImuSensor at trunk_base/imu/Imu and jaw_soft/head_imu/Imu.
  5. colors: duck_colors.usda (copied from ../duck_colors.usda) is referenced on top of the import, so the duck
     is cream and orange instead of gray. It changes looks only.
  Items 3 and 4 are what 06_add_sensors.py adds in Camera and IMUs; a duck built here already has them.
  The URDF's 25 <collision> shapes import as the duck's 25 colliders, so there is nothing to switch off.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import runpy
import shutil
import sys

from isaacsim import SimulationApp

ap = argparse.ArgumentParser()
ap.add_argument("--home", default=os.path.expanduser("~/microduck/robot-import"))
args, _ = ap.parse_known_args()
HERE = os.path.dirname(os.path.abspath(__file__))

app = SimulationApp({"headless": True})
from isaacsim.core.experimental.utils.app import enable_extension  # noqa: E402

for ext in ("isaacsim.asset.importer.urdf", "isaacsim.robot.schema"):
    enable_extension(ext)
app.update()

from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics  # noqa: E402
from isaacsim.asset.importer.urdf import URDFImporter, URDFImporterConfig  # noqa: E402

home = os.path.abspath(args.home)
os.makedirs(os.path.join(home, "urdf"), exist_ok=True)
res = {"home": home}

# 1. the URDF and its meshes
urdf = os.path.join(home, "urdf", "microduck.urdf")
src_urdf = os.path.join(HERE, "..", "urdf", "microduck.urdf")
if not (os.path.exists(urdf) and os.path.samefile(src_urdf, urdf)):
    shutil.copyfile(src_urdf, urdf)
src_meshes = os.path.join(HERE, "..", "urdf", "meshes")
meshes = os.path.join(home, "urdf", "meshes")
if not (os.path.isdir(meshes) and os.path.samefile(src_meshes, meshes)):
    shutil.copytree(src_meshes, meshes, dirs_exist_ok=True)
res["urdf"] = urdf

# the color overlay, kept beside my_microduck.usda
colors = os.path.join(home, "duck_colors.usda")
src_colors = os.path.join(HERE, "..", "duck_colors.usda")
if not (os.path.exists(colors) and os.path.samefile(src_colors, colors)):
    shutil.copyfile(src_colors, colors)
res["colors"] = colors

# 2. import with defaults. The importer writes <home>/microduck/; if that folder already holds an
#    import it would pick microduck_1/ instead, so clear the old import first (it is regenerated here).
old = os.path.join(home, "microduck")
if os.path.isfile(os.path.join(old, "microduck.usda")):
    shutil.rmtree(old)
# Floating base, no collisions from visuals: the importer's defaults.
cfg = URDFImporterConfig(urdf_path=urdf, usd_path=home, fix_base=False, collision_from_visuals=False)
res["imported_usd"] = URDFImporter(cfg).import_urdf()
print("imported", res["imported_usd"], flush=True)
app.update()

# 3. your layer on top of the import
STIFFNESS_DEG, DAMPING_DEG, ARMATURE, JOINT_FRICTION = 0.009676, 0.000925, 0.0018, 0.0048


def build_layer(imported_usda, out_usda):
    out = {}
    if os.path.exists(out_usda):
        os.remove(out_usda)
    stage = Usd.Stage.CreateNew(out_usda)
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    UsdPhysics.SetStageKilogramsPerUnit(stage, 1.0)
    root = stage.DefinePrim("/microduck", "Xform")
    stage.SetDefaultPrim(root)
    rel = "./" + os.path.relpath(imported_usda, os.path.dirname(os.path.abspath(out_usda)))
    root.GetReferences().AddReference(rel)
    # colors: the overlay goes in front of the import, so its material bindings win. Looks only.
    root.GetReferences().AddReference("./duck_colors.usda", position=Usd.ListPositionFrontOfPrependList)
    root.GetVariantSets().GetVariantSet("Physics").SetVariantSelection("physx")
    root.SetDocumentation("Learner's own Microduck: microduck.urdf -> URDF importer "
                          "(Isaac Sim 6.2), Physics=physx, plus the lesson's neck_pitch drive and joint friction. "
                          "Later modules reference this file at /World/Duck.")

    prims = list(Usd.PrimRange(root, Usd.TraverseInstanceProxies()))
    by_name = {}
    for p in prims:
        by_name.setdefault(p.GetName(), []).append(p)
    out["colliders_enabled"] = sum(1 for p in prims if p.HasAPI(UsdPhysics.CollisionAPI)
                                   and p.GetAttribute("physics:collisionEnabled").Get() is not False)

    # 1 + 2. joints: neck_pitch's drive and armature, friction on all 14
    joints = [p for p in prims if p.IsA(UsdPhysics.RevoluteJoint)]
    for j in joints:
        o = stage.OverridePrim(j.GetPath())
        o.CreateAttribute("physxJoint:jointFriction", Sdf.ValueTypeNames.Float).Set(JOINT_FRICTION)
        if j.GetName() == "neck_pitch":
            o.CreateAttribute("drive:angular:physics:stiffness", Sdf.ValueTypeNames.Float).Set(STIFFNESS_DEG)
            o.CreateAttribute("drive:angular:physics:damping", Sdf.ValueTypeNames.Float).Set(DAMPING_DEG)
            o.CreateAttribute("physxJoint:armature", Sdf.ValueTypeNames.Float).Set(ARMATURE)
    out["joints"] = [j.GetName() for j in joints]

    # 3. camera
    hc = [p for p in by_name.get("head_camera", []) if "jaw_soft" in str(p.GetPath())][0]
    cam = UsdGeom.Camera.Define(stage, hc.GetPath().AppendChild("Camera"))
    cam.CreateFocalLengthAttr(17.437)
    cam.CreateHorizontalApertureAttr(20.955)
    cam.CreateVerticalApertureAttr(11.787)
    cam.CreateClippingRangeAttr(Gf.Vec2f(0.01, 50.0))
    cam.AddOrientOp().Set(Gf.Quatf(-0.5, -0.5, 0.5, 0.5))
    cp = cam.GetPrim()
    cp.SetDocumentation("Head camera STAND-IN: 62 deg HFOV, render 1280 x 720 (Pollen camera-module spec). "
                        "Not a measured Microduck camera.")
    cp.SetCustomDataByKey("standIn", True)
    # Kit draws a camera's 50 m frustum as a big white slab. Invisible hides the slab; the camera still renders.
    UsdGeom.Imageable(cp).CreateVisibilityAttr().Set(UsdGeom.Tokens.invisible)
    cp.SetCustomDataByKey("resolution", Gf.Vec2i(1280, 720))
    out["camera"] = str(cp.GetPath())
    out["camera_visibility"] = "invisible"
    out["camera_hfov_deg"] = round(2 * math.degrees(math.atan(20.955 / 2 / 17.437)), 2)

    # 4. IMUs
    out["imus"] = []
    for mk in ("imu", "head_imu"):
        m = by_name[mk][0]
        s = stage.DefinePrim(m.GetPath().AppendChild("Imu"), "IsaacImuSensor")
        for a in ("linearAccelerationFilterWidth", "angularVelocityFilterWidth", "orientationFilterWidth"):
            s.CreateAttribute(a, Sdf.ValueTypeNames.Int).Set(1)
        out["imus"].append(str(s.GetPath()))

    stage.GetRootLayer().Save()
    # mass check on the composed result
    st = Usd.Stage.Open(out_usda)
    out["total_mass_kg"] = round(sum(UsdPhysics.MassAPI(p).GetMassAttr().Get() or 0.0
                                     for p in st.Traverse() if p.HasAPI(UsdPhysics.MassAPI)
                                     and p.HasAPI(UsdPhysics.RigidBodyAPI)), 4)
    out["articulation_root"] = [str(p.GetPath()) for p in st.Traverse() if p.HasAPI(UsdPhysics.ArticulationRootAPI)]
    out["my_usd"] = out_usda
    return out


res.update(build_layer(res["imported_usd"], os.path.join(home, "my_microduck.usda")))

# 6. instanceable on, as the lesson Turn On Instanceable does. The importer already ships every part
#    instanced, so this reports the count and changes nothing.
sys.path.insert(0, HERE)
import turn_on_instanceable  # noqa: E402

res["instanceable_parts"] = turn_on_instanceable.run(Usd.Stage.Open(res["my_usd"]), res["my_usd"])
json.dump(res, open(os.path.join(home, "build_result.json"), "w"), indent=1)
print("RESULT", json.dumps(res))
app.close()
