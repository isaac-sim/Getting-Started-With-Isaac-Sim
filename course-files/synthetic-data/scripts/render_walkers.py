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

"""Render labeled head-camera frames of a person walking across the duck's path (Isaac Sim 6.2, headless).

Run (Isaac Sim python):
  ./python.sh render_walkers.py --scene ~/microduck/synthetic-data/playroom_sdg.usda --out ~/microduck/synthetic-data/datasets/walkers
  ./python.sh render_walkers.py --scene ... --out ... --n 75 --seed 0 --character female_adult_police_01_new

What it does:
  1. Opens the playroom and switches off the standing person (/World/Person), so the only person is the walker.
  2. Bakes a NavMesh over the room floor (omni.anim.navigation), which the walker plans its route on.
  3. Adds one Isaac Sim character as a behavior agent (omni.anim.behavior, the system the Isaac Sim
     Replicator Agent extension uses for its characters) with the human motion library, labeled class=person.
  4. Plays the timeline and sends the walker back and forth across the duck's path with move_to, at a new
     distance from the duck on every crossing (seeded).
  5. Renders from a camera at the duck's head-camera pose (640x360, 62 deg HFOV) and writes
     OUT/images/*.jpg and OUT/annotations.json (COCO: ball = 1, person = 2), the same layout evaluate.py reads.

Rigid bodies and colliders in the room are switched off for rendering, so the duck stands still while the
timeline plays. With them on, the crowd system treats every toy and duck link as an obstacle and the
walker freezes in place (move_to stays RUNNING, then FAILED).
Characters and the motion library are referenced from the Isaac Sim 6.2 asset root by URL, never copied.
"""
import argparse, json, os, random, time

ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--scene", default="~/microduck/synthetic-data/playroom_sdg.usda", help="playroom USD (duck at /World/Duck)")
ap.add_argument("--out", default="~/microduck/synthetic-data/datasets/walkers")
ap.add_argument("--n", type=int, default=75, help="frames to write")
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--character", default="male_adult_construction_01_new",
                help="folder name under Isaac/People/Characters/ (the *_new characters carry the behavior rig)")
ap.add_argument("--every", type=int, default=4, help="sim frames (1/60 s) between saved frames")
ap.add_argument("--x-range", default="1.4,2.2", help="distance ahead of the duck at which the walker crosses, m")
ap.add_argument("--y-span", default="1.2", help="the walker crosses from y=-SPAN to y=+SPAN, m")
ap.add_argument("--camera", default="/World/Duck/Geometry/trunk_base/neck/neck_pitch/yaw_roll_motion/jaw_soft/head_camera/Camera",
                help="camera whose world pose the render camera copies")
ap.add_argument("--width", type=int, default=640)
ap.add_argument("--height", type=int, default=360)
ap.add_argument("--subframes", type=int, default=4)
args, _kit_args = ap.parse_known_args()  # isaac-run / Kit flags pass through

from isaacsim import SimulationApp
app = SimulationApp({"headless": True, "width": args.width, "height": args.height})

import numpy as np
from PIL import Image
import carb, omni.usd, omni.kit.commands, omni.timeline
from pxr import Usd, UsdGeom, UsdPhysics, Sdf, Gf
import isaacsim.core.experimental.utils.app as app_utils

for ext in ("omni.anim.navigation.bundle", "omni.anim.behavior.bundle"):
    app_utils.enable_extension(ext)
for _ in range(10): app.update()
import omni.replicator.core as rep
import omni.anim.navigation.core as nav
import omni.anim.behavior.core as bh
import isaacsim.core.experimental.utils.semantics as semantics_utils
from isaacsim.storage.native import get_assets_root_path

# Two crowd-system defaults stop the walker in this small room (both needed, set before the agent exists):
# auto-avoidance steers around every rigid body (toys, the duck) and pins the walker in place, and the
# "blocked" check ends move_to as FAILED after 1 s below 30 cm/s. The NavMesh already routes around furniture.
carb.settings.get_settings().set("/exts/omni.anim.behavior.core/enableAutoAvoidance", False)
carb.settings.get_settings().set("/exts/omni.anim.behavior.core/navBlockedTimeout", 1000.0)
rng = random.Random(args.seed)
ROOT = get_assets_root_path()
CHAR_URL = f"{ROOT}/Isaac/People/Characters/{args.character}/{args.character}.usd"
MOTION_URL = f"{ROOT}/Isaac/People/MotionLibrary/HumanMotionLibrary.usd"
out = os.path.expanduser(args.out)
os.makedirs(os.path.join(out, "images"), exist_ok=True)

# --- 1. scene
ctx = omni.usd.get_context()
ctx.open_stage(os.path.expanduser(args.scene))
for _ in range(30): app.update()
stage = ctx.get_stage()
static_person = stage.GetPrimAtPath("/World/Person")
if static_person.IsValid():
    static_person.SetActive(False)
# Rendering only: switch off rigid bodies and colliders (as gen_dataset.py does), so the duck stands
# still and nothing in the room pushes the walker around. The NavMesh is baked from the meshes.
n_phys = 0
for p in Usd.PrimRange(stage.GetPseudoRoot(), Usd.TraverseInstanceProxies()):
    if p.IsInstanceProxy():
        continue
    if p.HasAPI(UsdPhysics.RigidBodyAPI):
        UsdPhysics.RigidBodyAPI(p).CreateRigidBodyEnabledAttr(False); n_phys += 1
    if p.HasAPI(UsdPhysics.CollisionAPI):
        UsdPhysics.CollisionAPI(p).CreateCollisionEnabledAttr(False)
print(f"[walkers] rigid bodies switched off: {n_phys}", flush=True)

# Render camera: a copy of the head camera's world pose and lens, so the duck's physics can't move it.
src = stage.GetPrimAtPath(args.camera)
M = UsdGeom.Xformable(src).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
cam = UsdGeom.Camera.Define(stage, "/World/WalkerCam")
UsdGeom.Xformable(cam).AddTransformOp().Set(M)
s = UsdGeom.Camera(src)
cam.CreateFocalLengthAttr(s.GetFocalLengthAttr().Get())
cam.CreateHorizontalApertureAttr(s.GetHorizontalApertureAttr().Get())
cam.CreateVerticalApertureAttr(s.GetHorizontalApertureAttr().Get() * args.height / args.width)
cam.CreateClippingRangeAttr(Gf.Vec2f(0.01, 50))
cam_pos = M.ExtractTranslation()
print(f"[walkers] camera at {tuple(round(v, 3) for v in cam_pos)}", flush=True)

# --- 2. NavMesh over the 6 x 6 m room
# The NavMesh baker skips rigid bodies by default; include them so toys, furniture and the duck are
# obstacles the walker routes around.
for pre in ("/exts", "/persistent/exts"):
    carb.settings.get_settings().set(f"{pre}/omni.anim.navigation.core/navMesh/config/excludeRigidBodies", False)
omni.kit.commands.execute("CreateNavMeshVolumeCommand", parent_prim_path=Sdf.Path("/World"), volume_type=0)
vol = [p for p in stage.Traverse() if "NavMesh" in p.GetTypeName()][0]
vx = UsdGeom.Xformable(vol); vx.ClearXformOpOrder()
vx.AddTranslateOp().Set(Gf.Vec3d(0, 0, 0.5)); vx.AddScaleOp().Set(Gf.Vec3f(6.0, 6.0, 2.0))  # unit cube is 1 m
for _ in range(5): app.update()
# The NavMesh is baked from the geometry inside the volume. The playroom floor is a SimReady package
# fetched by URL and is not always loaded when the bake runs, so give the walker its own 6 x 6 m walk
# surface 2 mm under the floor's top face (hidden by the floor, never labeled).
ground = UsdGeom.Mesh.Define(stage, "/World/WalkerGround")
ground.CreatePointsAttr([(-3, -3, -0.002), (3, -3, -0.002), (3, 3, -0.002), (-3, 3, -0.002)])
ground.CreateFaceVertexCountsAttr([4]); ground.CreateFaceVertexIndicesAttr([0, 1, 2, 3])
ground.CreateExtentAttr([(-3, -3, -0.002), (3, 3, -0.002)])
for _ in range(10): app.update()
inav = nav.acquire_interface()
inav.start_navmesh_baking_and_wait()
for _ in range(30): app.update()
x_mid = sum(float(v) for v in args.x_range.split(",")) / 2
pth = inav.get_navmesh().query_shortest_path(start_pos=carb.Float3(x_mid, -1.0, 0.0), end_pos=carb.Float3(x_mid, 1.0, 0.0))
pts = pth.get_points() if pth else []
if not pts or abs(pts[0][0] - x_mid) > 0.1:
    raise SystemExit("[walkers] NavMesh doesn't cover the crossing area")
print(f"[walkers] navmesh ready: path across the duck's view has {len(pts)} points", flush=True)

# --- 3. walker
x_lo, x_hi = (float(v) for v in args.x_range.split(","))
span = float(args.y_span)
side = rng.choice([-1, 1])
start = (rng.uniform(x_lo, x_hi), side * span)
omni.kit.commands.execute("CreateBehaviorAgentCommand", character_prim_path=Sdf.Path("/World/Walker"),
                          character_asset_url=CHAR_URL, motion_library_prim_path=Sdf.Path("/World/HumanMotionLibrary"),
                          motion_library_asset_url=MOTION_URL, motion_library_skeleton_rig="Human",
                          position=Gf.Vec3d(start[0], start[1], 0.0))
for _ in range(20): app.update()
semantics_utils.add_labels("/World/Walker", labels="person", taxonomy="class")
skel = [p for p in Usd.PrimRange(stage.GetPrimAtPath("/World/Walker")) if p.GetTypeName() == "SkelRoot"][0]

# --- 4. annotators
rp = rep.create.render_product(cam.GetPath().pathString, (args.width, args.height))
rgb_a = rep.AnnotatorRegistry.get_annotator("rgb"); rgb_a.attach(rp)
bb_a = rep.AnnotatorRegistry.get_annotator("bounding_box_2d_tight", init_params={"semanticTypes": ["class"]}); bb_a.attach(rp)

# --- 5. play: one app update = 1/60 s of sim time, however long the render takes
settings = carb.settings.get_settings()
settings.set("/app/player/useFixedTimeStepping", True)
tl = omni.timeline.get_timeline_interface()
tl.set_play_every_frame(True)
tl.set_end_time(1e6)
tl.play()
behavior = bh.acquire_interface()
agent = None
for i in range(1200):
    app.update()
    agent = behavior.get_agent(str(skel.GetPath()))
    if agent is not None:
        break
if agent is None:
    raise SystemExit("[walkers] behavior agent never became ready")
print(f"[walkers] agent ready after {i} updates", flush=True)
for _ in range(30): app.update()  # settle into the idle stance


def new_leg():
    global side
    side = -side
    tgt = (rng.uniform(x_lo, x_hi), side * span)
    return agent.move_to(target=carb.Float3(tgt[0], tgt[1], 0.0)), tgt


def pos():
    return np.array(tuple(agent.get_world_translation())[:2])


# Sometimes a fresh move_to stays RUNNING with the walker standing still. Re-send it until the walker
# has actually moved 10 cm, then start recording; the same watchdog runs between saved frames.
task, tgt = new_leg()
for attempt in range(20):
    p0 = pos()
    for _ in range(45): app.update()
    if np.linalg.norm(pos() - p0) > 0.10: break
    task = agent.move_to(target=carb.Float3(tgt[0], tgt[1], 0.0))
print(f"[walkers] walking after {attempt} re-sends", flush=True)
coco = {"info": {"description": "Microduck head camera, walking person", "args": vars(args)},
        "categories": [{"id": 1, "name": "ball"}, {"id": 2, "name": "person"}], "images": [], "annotations": []}
CAT = {"ball": 1, "person": 2}
ann_id, fi, t0, legs, resends = 0, 0, time.time(), 1, 0
hist = []
while fi < args.n:
    for _ in range(args.every):
        app.update()
    status = agent.get_task_status(task)
    if status != bh.BehaviorTaskStatus.RUNNING:
        if status == bh.BehaviorTaskStatus.FAILED:
            print(f"[walkers] leg {legs} to {tuple(round(v, 2) for v in tgt)} failed; next leg", flush=True)
        task, tgt = new_leg(); legs += 1; hist = []
    hist.append(pos())
    if len(hist) > 12 and np.linalg.norm(hist[-1] - hist[-12]) < 0.05 and np.linalg.norm(hist[-1] - np.array(tgt)) > 0.3:
        task = agent.move_to(target=carb.Float3(tgt[0], tgt[1], 0.0)); resends += 1; hist = []
    rep.orchestrator.step(rt_subframes=args.subframes, delta_time=0.0, pause_timeline=False)
    bb = bb_a.get_data()
    img = np.asarray(rgb_a.get_data())[..., :3]
    fn = f"{fi:06d}.jpg"
    Image.fromarray(img.astype(np.uint8)).save(os.path.join(out, "images", fn), quality=92)
    wp = tuple(round(v, 3) for v in agent.get_world_translation())
    coco["images"].append({"id": fi, "file_name": fn, "width": args.width, "height": args.height,
                           "walker_xy": wp[:2], "leg": legs, "sim_time": round(tl.get_current_time(), 3)})
    id2l = {int(k): v for k, v in bb["info"]["idToLabels"].items()}
    for r in bb["data"]:
        lab = id2l.get(int(r["semanticId"]), {}).get("class", "").split(",")[0].strip()
        if lab not in CAT:
            continue
        x0, y0, x1, y1 = float(r["x_min"]), float(r["y_min"]), float(r["x_max"]), float(r["y_max"])
        w, h = x1 - x0 + 1, y1 - y0 + 1
        if w < 4 or h < 4 or (lab == "person" and w * h < 150):
            continue
        ann_id += 1
        coco["annotations"].append({"id": ann_id, "image_id": fi, "category_id": CAT[lab], "bbox": [x0, y0, w, h],
                                    "area": w * h, "iscrowd": 0})
    if fi % 25 == 0:
        print(f"[walkers] frame {fi} leg {legs} walker {wp} boxes so far {ann_id} {time.time() - t0:.0f}s", flush=True)
    fi += 1
tl.stop()
json.dump(coco, open(os.path.join(out, "annotations.json"), "w"))
n_p = sum(a["category_id"] == 2 for a in coco["annotations"])
print(f"[walkers] stall re-sends during recording: {resends}", flush=True)
print(f"[walkers] done: {fi} frames, {legs} crossings, {n_p} person boxes, {ann_id - n_p} ball boxes -> {out}", flush=True)
app.close()
