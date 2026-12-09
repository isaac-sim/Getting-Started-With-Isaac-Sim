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

"""Render labeled frames from the duck's head camera with Replicator (lesson 02).

Run from the Isaac Sim folder:
  ./python.sh ~/microduck/synthetic-data/scripts/render_first.py                  20 frames, golf ball unlabeled -> first20
  ./python.sh ~/microduck/synthetic-data/scripts/render_first.py --label-golf     the same, golf ball labeled    -> first20_labeled
  ./python.sh ~/microduck/synthetic-data/scripts/render_first.py --label-golf --n 50 --out labeled50

The SimReady golf ball is always added at /World/GolfBall (--no-golf leaves it out).

Each frame moves the balls and the person to new, seeded spots on the floor in front of the duck, then
renders. The same --seed always gives the same layouts, so two runs can be compared label by label
(diff_labels.py). Output goes to ~/microduck/synthetic-data/datasets/<--out>/:
  rgb_000000.png                              the head-camera image
  bounding_box_2d_tight_000000.npy            one row per labeled object: semanticId, x_min, y_min, x_max, y_max, ...
  bounding_box_2d_tight_labels_000000.json    semanticId -> {"class": "ball"}
  bounding_box_2d_tight_prim_paths_000000.json which prim each row came from
  params.jsonl                              our own record: where each ball and the person were, and how far away

--hide chooses how a ball that sits out a frame is hidden: park (move it under the floor and let the scene
settle one step) or visibility (switch it invisible, render straight away).
"""
import argparse, json, math, os, random, time

ap = argparse.ArgumentParser(description="Render labeled head-camera frames of the playroom.")
ap.add_argument("--scene", default="~/microduck/synthetic-data/playroom_sdg.usda")
ap.add_argument("--out", default=None, help="folder name under ~/microduck/synthetic-data/datasets/ "
                "(default: first<n>, or first<n>_labeled with --label-golf)")
ap.add_argument("--n", type=int, default=20, help="number of frames")
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--width", type=int, default=640)
ap.add_argument("--height", type=int, default=360)
ap.add_argument("--camera", default=None, help="camera prim path (default: the duck's head camera, CAMERA below)")
ap.add_argument("--no-golf", action="store_true", help="leave out the SimReady golf ball")
ap.add_argument("--label-golf", action="store_true", help="give the golf ball the class: ball label")
ap.add_argument("--hide", default="park", choices=["park", "visibility"])
ap.add_argument("--light", action="append", default=[], metavar="PRIM=INTENSITY",
                help="set a light's intensity before rendering, e.g. /World/SunLight=0 (repeatable)")
args, _ = ap.parse_known_args()
if args.no_golf and args.label_golf:
    ap.error("--label-golf needs the golf ball, so it can't be used with --no-golf")
if args.out is None:
    args.out = f"first{args.n}" + ("_labeled" if args.label_golf else "")

from isaacsim import SimulationApp
app = SimulationApp({"headless": True})

import omni.usd
import omni.replicator.core as rep
from pxr import Gf, Sdf, Usd, UsdGeom

# The camera the frames are rendered from: the duck's head camera. If your camera has another prim path,
# pass it with --camera (select the Camera prim in the Stage panel, right-click > Copy Prim Path).
CAMERA = "/World/Duck/Geometry/trunk_base/neck/neck_pitch/yaw_roll_motion/jaw_soft/head_camera/Camera"
CAMERA = args.camera or CAMERA

GOLF_URL = ("https://huggingface.co/datasets/nvidia/simready-assets/resolve/a72e6a76d53501cbf5a719910a674eb2c1f6f161/"
            "misc_golfBall_a01/simready_usd/sm_misc_golfBall_a01_01.usd")
OUT = os.path.join(os.path.expanduser("~/microduck/synthetic-data/datasets"), args.out)
rng = random.Random(args.seed)



def wait_for_loading():
    """Update the app until every referenced asset has finished loading."""
    for i in range(1200):
        app.update()
        if i > 30 and ctx.get_stage_loading_status()[2] == 0:
            break


# --- open the scene
ctx = omni.usd.get_context()
ctx.open_stage(os.path.expanduser(args.scene))
stage = ctx.get_stage()
wait_for_loading()
if not stage.GetPrimAtPath(CAMERA).IsValid():
    cams = [str(p.GetPath()) for p in stage.Traverse() if p.IsA(UsdGeom.Camera)]
    raise SystemExit(f"No camera at {CAMERA}. Cameras in this scene:\n  " + "\n  ".join(cams))

for spec in args.light:
    path, value = spec.split("=")
    stage.GetPrimAtPath(path).GetAttribute("inputs:intensity").Set(float(value))

if not args.no_golf:
    golf = stage.DefinePrim("/World/GolfBall", "Xform")
    golf.GetReferences().AddReference(GOLF_URL)
    if args.label_golf:
        # The label that turns the golf ball into a "ball" for the box annotator.
        golf.ApplyAPI("SemanticsLabelsAPI", "class")
        golf.CreateAttribute("semantics:labels:class", Sdf.ValueTypeNames.TokenArray).Set(["ball"])
    wait_for_loading()
    t_end = time.time() + 300            # the mesh comes over the network: wait up to 5 min until it has a size
    while time.time() < t_end:
        if not UsdGeom.BBoxCache(Usd.TimeCode.Default(), ["default", "render"]).ComputeWorldBound(golf).ComputeAlignedRange().IsEmpty():
            break
        app.update()
    else:
        raise SystemExit(f"The golf ball did not load from {GOLF_URL}. Check your network and run again.")


def diameter(prim):
    """Ball size from its bounding box (m)."""
    box = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ["default", "render"]).ComputeWorldBound(prim).ComputeAlignedRange()
    return max(box.GetSize()[0], box.GetSize()[1])


# Every active ball the frames move: the main ball, any labeled ball switched on in the scene, and the golf ball.
balls = [stage.GetPrimAtPath("/World/Ball120")]
if stage.GetPrimAtPath("/World/Balls").IsValid():
    balls += [p for p in stage.GetPrimAtPath("/World/Balls").GetChildren() if p.IsActive()]
if not args.no_golf:
    balls.append(stage.GetPrimAtPath("/World/GolfBall"))
person = stage.GetPrimAtPath("/World/Person")      # a scene without a person leaves it invalid and skips it
sizes = {str(b.GetPath()): diameter(b) for b in balls}
# Plain USD spheres have their origin at the center; SimReady balls have it at the bottom.
lift = {str(b.GetPath()): (sizes[str(b.GetPath())] / 2 if b.IsA(UsdGeom.Sphere) else 0.0) for b in balls}

cam_xf = UsdGeom.Xformable(stage.GetPrimAtPath(CAMERA)).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
cam_pos = cam_xf.ExtractTranslation()
hfov = 2 * math.atan(stage.GetPrimAtPath(CAMERA).GetAttribute("horizontalAperture").Get() / 2 /
                     stage.GetPrimAtPath(CAMERA).GetAttribute("focalLength").Get())
fwd = cam_xf.TransformDir(Gf.Vec3d(0, 0, -1))           # USD cameras look down their -Z axis
yaw0 = math.atan2(fwd[1], fwd[0])


def set_pos(prim, xyz):
    x = UsdGeom.Xformable(prim)
    op = next((o for o in x.GetOrderedXformOps() if o.GetOpType() == UsdGeom.XformOp.TypeTranslate), None)
    (op or x.AddTranslateOp()).Set(Gf.Vec3d(*xyz))


def floor_spot(d_min, d_max, taken):
    """Seeded floor point in front of the camera, inside 80% of the view width, 0.3 m from earlier ones."""
    for _ in range(50):
        d = rng.uniform(d_min, d_max)
        a = yaw0 + rng.uniform(-0.4, 0.4) * hfov
        x, y = cam_pos[0] + d * math.cos(a), cam_pos[1] + d * math.sin(a)
        if all((x - u) ** 2 + (y - v) ** 2 > 0.3 ** 2 for u, v in taken) and abs(x) < 2.8 and abs(y) < 2.8:
            break
    taken.append((x, y))
    return x, y


PARK = {}


def hide(prim):
    if args.hide == "visibility":
        UsdGeom.Imageable(prim).MakeInvisible()
    else:  # park far away under the floor, out of every camera's view
        k = PARK.setdefault(str(prim.GetPath()), len(PARK))
        set_pos(prim, (20.0 + k, 20.0, -5.0))


def show(prim, xyz):
    set_pos(prim, xyz)
    if args.hide == "visibility":
        UsdGeom.Imageable(prim).MakeVisible()


def place_everything():
    """One seeded layout: each ball in view with p = 0.7 (at least one), the person with p = 0.8."""
    taken, rec = [], {"balls": [], "person": None}
    shown = [b for b in balls if rng.random() < 0.7] or [rng.choice(balls)]
    for b in balls:
        if b in shown:
            x, y = floor_spot(0.8, 2.6, taken)    # nearer than ~0.8 m a ball on the floor is below the view
            z = lift[str(b.GetPath())]
            show(b, (x, y, z))
            c = Gf.Vec3d(x, y, z + (0 if z else sizes[str(b.GetPath())] / 2))   # ball center
            rec["balls"].append({"prim": str(b.GetPath()), "diameter_m": round(sizes[str(b.GetPath())], 4),
                                 "xyz": [round(v, 3) for v in c], "dist_m": round((c - cam_pos).GetLength(), 3)})
        else:
            hide(b)
    if rng.random() < 0.8:
        x, y = floor_spot(1.2, 2.7, taken)
        if person.IsValid():
            show(person, (x, y, 0.0))
            rec["person"] = {"xyz": [round(x, 3), round(y, 3), 0.0],
                             "dist_m": round(math.hypot(x - cam_pos[0], y - cam_pos[1]), 3)}
    elif person.IsValid():
        hide(person)
    return rec


# --- render product on the camera, and a BasicWriter that saves RGB + tight 2D boxes for the "class" labels
rp = rep.create.render_product(CAMERA, (args.width, args.height))
writer = rep.writers.get("BasicWriter")
writer.initialize(output_dir=OUT, rgb=True, bounding_box_2d_tight=True, semantic_types=["class"],
                  frame_padding=6)
writer.attach([rp], trigger=None)        # we decide when it writes: writer.schedule_write()
os.makedirs(OUT, exist_ok=True)
params = open(os.path.join(OUT, "params.jsonl"), "w")

for _ in range(3):                       # warm-up renders so materials and textures are loaded
    rep.orchestrator.step(rt_subframes=4, delta_time=0.0)
t0 = time.time()
for i in range(args.n):
    rec = place_everything()
    if args.hide == "park":
        rep.orchestrator.step(rt_subframes=1, delta_time=0.0)   # settle: let the annotators see the move
    writer.schedule_write()
    rep.orchestrator.step(rt_subframes=4, delta_time=0.0)
    params.write(json.dumps({"frame": i, "seed": args.seed, "camera": CAMERA, "width": args.width,
                             "height": args.height, "hfov_deg": round(math.degrees(hfov), 2),
                             "camera_xyz": [round(v, 3) for v in cam_pos], **rec}) + "\n")
rep.orchestrator.wait_until_complete()
params.close()
dt = time.time() - t0
print(f"Wrote {args.n} frames to {OUT} ({dt / max(1, args.n):.2f} s per frame)", flush=True)
app.close()
