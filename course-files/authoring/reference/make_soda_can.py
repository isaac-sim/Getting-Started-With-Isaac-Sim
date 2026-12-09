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

"""Build a 12 fl oz soda can as a SimReady prop: ~/microduck/authoring/assets/soda_can/soda_can.usda.

Pure pxr, so it runs in Isaac Sim's Script Editor or any Python with pxr. Measured values are at the top.
"""
import os
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdShade, UsdSemantics

OUT = os.path.expanduser("~/microduck/authoring/assets/soda_can/soda_can.usda")
HEIGHT, DIAMETER = 0.123, 0.066   # m, from the ruler
MASS = 0.384                      # kg: 370 g of cola (USDA) plus a 14 g empty can
LABEL, QCODE = "can", "Q1121690"

os.makedirs(os.path.dirname(OUT), exist_ok=True)
# Run it again to change a value: if the can is still open in Isaac Sim, clear its layer instead of creating a new one.
layer = Sdf.Layer.FindOrOpen(OUT)
if layer:
    layer.Clear()
else:
    layer = Sdf.Layer.CreateNew(OUT)
stage = Usd.Stage.Open(layer)
UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
UsdGeom.SetStageMetersPerUnit(stage, 1.0)

root = UsdGeom.Xform.Define(stage, "/soda_can").GetPrim()
stage.SetDefaultPrim(root)
Usd.ModelAPI(root).SetKind("component")

# Origin at the bottom of the can, so Translate Z = 0 puts it on the floor.
body = UsdGeom.Cylinder.Define(stage, "/soda_can/Body")
body.GetAxisAttr().Set("Z")
body.GetRadiusAttr().Set(DIAMETER / 2)
body.GetHeightAttr().Set(HEIGHT)
body.AddTranslateOp().Set(Gf.Vec3d(0, 0, HEIGHT / 2))
body.GetExtentAttr().Set([(-DIAMETER / 2, -DIAMETER / 2, -HEIGHT / 2), (DIAMETER / 2, DIAMETER / 2, HEIGHT / 2)])

# Rigid body and mass on the root, collider on the shape.
UsdPhysics.RigidBodyAPI.Apply(root)
root.AddAppliedSchema("PhysxRigidBodyAPI")   # by name, so plain pxr works without the PhysX schemas
UsdPhysics.MassAPI.Apply(root).CreateMassAttr(MASS)
UsdPhysics.CollisionAPI.Apply(body.GetPrim())

# Looks: a visual material for the eye and a physics material for the engine.
UsdGeom.Scope.Define(stage, "/soda_can/Looks")
paint = UsdShade.Material.Define(stage, "/soda_can/Looks/can_red")
shader = UsdShade.Shader.Define(stage, "/soda_can/Looks/can_red/Shader")
shader.CreateIdAttr("UsdPreviewSurface")
shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set((0.75, 0.05, 0.05))
shader.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(0.9)
shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.3)
paint.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
mat = UsdShade.Material.Define(stage, "/soda_can/Looks/can_aluminum")
pm = UsdPhysics.MaterialAPI.Apply(mat.GetPrim())
pm.CreateStaticFrictionAttr(0.4)
pm.CreateDynamicFrictionAttr(0.4)
pm.CreateRestitutionAttr(0.1)
binding = UsdShade.MaterialBindingAPI.Apply(body.GetPrim())
binding.Bind(paint)
binding.Bind(mat, UsdShade.Tokens.weakerThanDescendants, "physics")

# Semantic labels on the root.
for name, value in (("class", LABEL), ("wikidata_qcode", QCODE)):
    UsdSemantics.LabelsAPI.Apply(root, name).CreateLabelsAttr([value])

stage.GetRootLayer().Save()
print("saved", OUT)
