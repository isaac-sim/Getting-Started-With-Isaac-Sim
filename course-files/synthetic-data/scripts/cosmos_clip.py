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

"""Render a short head-camera clip for Cosmos Transfer, with the course's box labels per frame (lesson O3).

Run (Isaac Sim python, 6.2):
  ./python.sh cosmos_clip.py --scene ~/microduck/synthetic-data/milestones/sdg-02-end.usda --out ~/microduck/synthetic-data/datasets/cosmos_clip

The duck's head camera dollies 0.45 m toward the big blue ball while the small orange ball rolls across the
floor in front of it. Each frame is rendered once and every annotator reads that same frame, so the control
videos and the boxes line up exactly. Writes to OUT:
  rgb/rgb_0000.png ...                 the render (Cosmos derives edges and blur from it)
  depth/depth_0000.png ...             relative depth, near = light (gray, 3 channels)
  seg/seg_0000.png ...                 flat-color semantic segmentation
  labels/bounding_box_2d_tight_0000.npy (+ _labels_ and _prim_paths_ json)   the boxes, one set per frame
Encode the three folders to MP4 with ffmpeg (see the lesson) and send them to Cosmos.
Rigid bodies and colliders are switched off so the balls move only where this script puts them.
"""
import argparse, os

ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--scene", default="~/microduck/synthetic-data/milestones/sdg-02-end.usda")
ap.add_argument("--out", default="~/microduck/synthetic-data/datasets/cosmos_clip")
ap.add_argument("--frames", type=int, default=121, help="121 frames = 4 s at 30 fps, what the model takes in one chunk")
ap.add_argument("--width", type=int, default=1280)
ap.add_argument("--height", type=int, default=720)
ap.add_argument("--camera", default="/World/Duck/Geometry/trunk_base/neck/neck_pitch/yaw_roll_motion/jaw_soft/head_camera/Camera")
args, _ = ap.parse_known_args()

from isaacsim import SimulationApp
app = SimulationApp({"headless": True})

import numpy as np
from PIL import Image
import omni.usd, omni.replicator.core as rep
from pxr import Usd, UsdGeom, UsdPhysics, Gf

out = os.path.expanduser(args.out)
for d in ("rgb", "depth", "seg", "labels"):
    os.makedirs(os.path.join(out, d), exist_ok=True)

ctx = omni.usd.get_context()
ctx.open_stage(os.path.expanduser(args.scene))
for i in range(3000):
    app.update()
    if i > 60 and ctx.get_stage_loading_status()[2] == 0:
        break
stage = ctx.get_stage()

for p in Usd.PrimRange(stage.GetPseudoRoot()):
    if p.HasAPI(UsdPhysics.RigidBodyAPI):
        UsdPhysics.RigidBodyAPI(p).CreateRigidBodyEnabledAttr(False)
    if p.HasAPI(UsdPhysics.CollisionAPI):
        UsdPhysics.CollisionAPI(p).CreateCollisionEnabledAttr(False)

# Render camera: a copy of the head camera's pose and lens that the script can move.
src = stage.GetPrimAtPath(args.camera)
M = UsdGeom.Xformable(src).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
cam = UsdGeom.Camera.Define(stage, "/World/ClipCam")
cam_op = UsdGeom.Xformable(cam).AddTransformOp()
s = UsdGeom.Camera(src)
cam.CreateFocalLengthAttr(s.GetFocalLengthAttr().Get())
cam.CreateHorizontalApertureAttr(s.GetHorizontalApertureAttr().Get())
cam.CreateVerticalApertureAttr(s.GetHorizontalApertureAttr().Get() * args.height / args.width)
cam.CreateClippingRangeAttr(Gf.Vec2f(0.01, 50))
fwd = M.TransformDir(Gf.Vec3d(0, 0, -1)); fwd[2] = 0; fwd = fwd.GetNormalized()
print("camera at", M.ExtractTranslation(), "looks along", fwd, flush=True)

big, small = stage.GetPrimAtPath("/World/Ball120"), stage.GetPrimAtPath("/World/Ball70")
small.SetActive(True)


def put(prim, xyz):
    x = UsdGeom.Xformable(prim)
    op = next((o for o in x.GetOrderedXformOps() if o.GetOpType() == UsdGeom.XformOp.TypeTranslate), None)
    (op or x.AddTranslateOp()).Set(Gf.Vec3d(*xyz))


rp = rep.create.render_product(cam.GetPath().pathString, (args.width, args.height))
ann = {"rgb": rep.AnnotatorRegistry.get_annotator("rgb"),
       "depth": rep.AnnotatorRegistry.get_annotator("distance_to_image_plane"),
       "seg": rep.AnnotatorRegistry.get_annotator("semantic_segmentation", init_params={"colorize": True})}
for a in ann.values():
    a.attach([rp])
writer = rep.writers.get("BasicWriter")
writer.initialize(output_dir=os.path.join(out, "labels"), bounding_box_2d_tight=True, semantic_types=["class"], frame_padding=4)
writer.attach([rp], trigger=None)

# the big ball sits ahead and to the left of the path; the small one crosses the view, left to right
cx, cy = M.ExtractTranslation()[0], M.ExtractTranslation()[1]
side = Gf.Vec3d(-fwd[1], fwd[0], 0)       # to the camera's left


def at(forward, left, z):
    return Gf.Vec3d(cx, cy, 0) + fwd * forward + side * left + Gf.Vec3d(0, 0, z)


put(big, at(1.5, 0.35, 0.06))
for _ in range(10):
    rep.orchestrator.step(rt_subframes=8, delta_time=0.0)
n = args.frames
for i in range(n):
    t = i / (n - 1)
    d = Gf.Matrix4d(M); d.SetTranslateOnly(M.ExtractTranslation() + fwd * (0.45 * t))
    cam_op.Set(d)
    put(small, at(1.15, 0.85 - 1.7 * t, 0.035))            # 1.7 m in 4 s across the view
    rep.orchestrator.step(rt_subframes=8, delta_time=0.0, pause_timeline=True)
    writer.schedule_write()
    rep.orchestrator.step(rt_subframes=1, delta_time=0.0)
    rgb = ann["rgb"].get_data()[..., :3]
    dep = np.asarray(ann["depth"].get_data(), dtype=np.float32)
    seg = ann["seg"].get_data()["data"]
    seg = seg.reshape(args.height, args.width, -1)[..., :3] if seg.ndim == 1 else seg[..., :3]
    # relative depth, near = light: invert between the nearest and 6 m
    g = (1 - np.clip((dep - 0.2) / 5.8, 0, 1)); g = (np.nan_to_num(g) * 255).astype(np.uint8)
    Image.fromarray(np.asarray(rgb, dtype=np.uint8)).save(f"{out}/rgb/rgb_{i:04d}.png")
    Image.fromarray(np.stack([g] * 3, -1)).save(f"{out}/depth/depth_{i:04d}.png")
    Image.fromarray(np.asarray(seg, dtype=np.uint8)).save(f"{out}/seg/seg_{i:04d}.png")
    if i % 20 == 0:
        print("frame", i, flush=True)
rep.orchestrator.wait_until_complete()
print("wrote", n, "frames to", out, flush=True)
app.close()
