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

"""Render a randomized, seeded dataset from the duck's head camera in your playroom.

Run from the Isaac Sim folder:
  ./python.sh ~/microduck/synthetic-data/scripts/generate.py --seed 1 --n 100 --out seeded_100
  ./python.sh ~/microduck/synthetic-data/scripts/generate.py --seed 1 --start 0 --n 1 --out frame0_again
  ./python.sh ~/microduck/synthetic-data/scripts/generate.py --seed 1 --n 100 --out swapped --swap-order
  ./python.sh ~/microduck/synthetic-data/scripts/generate.py --ranges ~/microduck/synthetic-data/scripts/ranges_lamp_bug.json --out lamp_bug
  ./python.sh ~/microduck/synthetic-data/scripts/generate.py --seed 1 --n 100 --out grain_matched --grain 0.30

Output, in ~/microduck/synthetic-data/datasets/<--out>/ (Replicator BasicWriter layout):
  rgb_000000.png                              the head-camera image, 640 x 360
  bounding_box_2d_tight_000000.npy            one row per labeled object in view (x_min, y_min, x_max, y_max, ...)
  bounding_box_2d_tight_labels_000000.json    semantic id -> {"class": "ball" | "person" | "toy"}
  bounding_box_2d_tight_prim_paths_000000.json
  params.jsonl                                one line per frame: every value the randomizers drew

How it works: each frame, six randomizers run in a fixed order (camera, balls, toys, person, floor,
lighting). Each has its own random stream, built from --seed, the randomizer's name and the frame
number, so frame 412 comes out the same whether you render 0-999 or only 412 (--start 412 --n 1).
Objects a frame doesn't use are parked under the floor, never hidden. The scene file is never saved:
every change goes to the session layer.
"""
import argparse, json, math, os, random, time

HOME = os.path.expanduser("~/microduck/synthetic-data")
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--scene", default=os.path.join(HOME, "playroom_sdg.usda"), help="playroom to render")
ap.add_argument("--out", default="randomized", help="run folder name under ~/microduck/synthetic-data/datasets/ (or an absolute path)")
ap.add_argument("--seed", type=int, default=1, help="one seed for the whole dataset")
ap.add_argument("--n", type=int, default=100, help="number of frames to render")
ap.add_argument("--start", type=int, default=0, help="first frame index (re-render one frame with --start K --n 1)")
ap.add_argument("--lighting", default="random", choices=["random", "fixed", "shifted"])
ap.add_argument("--ranges", default=os.path.join(HERE, "ranges.json"), help="randomization ranges (JSON)")
ap.add_argument("--swap-order", action="store_true", help="run the toys randomizer after the person (lesson 03)")
ap.add_argument("--ball-distance", type=float, nargs=2, metavar=("NEAR", "FAR"),
                help="override the ball distance range in meters (lesson 04: --ball-distance 2 3 for a far-ball top-up)")
ap.add_argument("--subframes", type=int, default=4, help="RTX subframes per saved image")
ap.add_argument("--min-balls", type=int, default=0, choices=[0, 1],
                help="1: every frame gets at least one ball (drops the 0 from balls.count), as in the course's test sets")
ap.add_argument("--size", type=int, nargs=2, default=[640, 360], metavar=("W", "H"), help="image size in pixels")
ap.add_argument("--meta", action="store_true",
                help="also write meta.jsonl: each frame's camera matrix, ball centers and radii, and the person's feet (lesson 07)")
ap.add_argument("--grain", default="0",
                help="the sim camera's film grain amount: one value, or LOW,HIGH to draw a new amount for every frame "
                     "(lesson O5: 0.30 gives a noise sigma of about 14 gray levels)")
args, _ = ap.parse_known_args()  # Isaac Sim adds its own flags

from isaacsim import SimulationApp
app = SimulationApp({"headless": True, "width": args.size[0], "height": args.size[1]})

import carb, omni.usd, omni.kit.app
# Load materials and references before rendering, not in the background, so no frame shows a
# placeholder: the same frame must look the same in every run.
for key in ("/rtx/materialDb/syncLoads", "/rtx/hydra/materialSyncLoads", "/omni.kit.plugin/syncUsdLoads"):
    carb.settings.get_settings().set(key, True)
import omni.replicator.core as rep
from pxr import Gf, Sdf, UsdGeom, UsdLux, UsdPhysics, UsdShade

R = json.load(open(os.path.expanduser(args.ranges)))
if args.ball_distance:
    R["balls"]["distance_m"] = args.ball_distance
OUT = args.out if os.path.isabs(args.out) else os.path.join(HOME, "datasets", args.out)
if os.path.exists(os.path.join(OUT, "params.jsonl")):
    raise SystemExit(f"{OUT} already holds a run. Pick a new --out name.")
os.makedirs(OUT, exist_ok=True)
MDL = "https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/6.2/NVIDIA/Materials/Base/{}.mdl"
HEAD_CAM = "/World/Duck/Geometry/trunk_base/neck/neck_pitch/yaw_roll_motion/jaw_soft/head_camera/Camera"
ROOM = 2.4          # objects stay inside +-2.4 m (the walls are at +-3.0 m)
PARK_Z = -5.0       # "parked": well under the 6 x 6 m floor slab (deep enough for a standing person)

# ---------------------------------------------------------------- open the playroom
ctx = omni.usd.get_context()
ctx.open_stage(os.path.expanduser(args.scene))
stage = ctx.get_stage()
stage.SetEditTarget(stage.GetSessionLayer())   # edits never touch your scene file


def P(path):
    return stage.GetPrimAtPath(path)


def set_xform(prim, xyz, yaw_deg=0.0):
    """Move a prim: translate + rotateZ, written over whatever the scene authored."""
    x = UsdGeom.Xformable(prim)
    x.ClearXformOpOrder()
    x.AddTranslateOp().Set(Gf.Vec3d(*xyz))      # double3, as the playroom authors it
    x.AddRotateZOp().Set(yaw_deg)                # float


PARK_SLOT = {}


def park(prim):
    """Put an unused object under the floor (each in its own spot)."""
    k = PARK_SLOT.setdefault(prim.GetPath(), len(PARK_SLOT))
    set_xform(prim, (-2.5 + 0.35 * (k % 15), -2.5 + 0.35 * (k // 15), PARK_Z))


def preview_material(path, rgb):
    m = UsdShade.Material.Define(stage, path)
    sh = UsdShade.Shader.Define(stage, path + "/Shader")
    sh.CreateIdAttr("UsdPreviewSurface")
    sh.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*rgb))
    sh.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.5)
    m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(), "surface")
    return m, sh


def mdl_material(path, name):
    m = UsdShade.Material.Define(stage, path)
    sh = UsdShade.Shader.Define(stage, path + "/Shader")
    sh.SetSourceAsset(MDL.format(name), "mdl")
    sh.SetSourceAssetSubIdentifier(name.split("/")[-1], "mdl")
    m.CreateSurfaceOutput("mdl").ConnectToSource(sh.ConnectableAPI(), "out")
    return m


# ---------------------------------------------------------------- one-time scene setup
# The head camera: same lens as the duck's, but we pose it ourselves, so the duck is switched off.
lens = UsdGeom.Camera(P(HEAD_CAM)) if P(HEAD_CAM).IsValid() else None
cam = UsdGeom.Camera.Define(stage, "/World/SDGHeadCamera")
cam.CreateFocalLengthAttr(lens.GetFocalLengthAttr().Get() if lens else 17.437)
cam.CreateHorizontalApertureAttr(lens.GetHorizontalApertureAttr().Get() if lens else 20.955)
cam.CreateVerticalApertureAttr(lens.GetVerticalApertureAttr().Get() if lens else 11.787)
cam.CreateClippingRangeAttr(Gf.Vec2f(0.01, 50))
HFOV = math.degrees(2 * math.atan(cam.GetHorizontalApertureAttr().Get() / 2 / cam.GetFocalLengthAttr().Get()))
VFOV = math.degrees(2 * math.atan(cam.GetVerticalApertureAttr().Get() / 2 / cam.GetFocalLengthAttr().Get()))
P("/World/Duck").SetActive(False)

# Rendering only: nothing should fall or roll between frames, so rigid bodies are switched off.
for prim in stage.Traverse():
    if prim.HasAPI(UsdPhysics.RigidBodyAPI):
        UsdPhysics.RigidBodyAPI(prim).CreateRigidBodyEnabledAttr(False)

# Balls: two plain spheres (size and color change per frame) and the playroom's SimReady golf and ping-pong balls.
SPHERES = []
for i, path in enumerate(["/World/Ball120", "/World/Balls/Ball50Yellow"]):
    P(path).SetActive(True)
    m, sh = preview_material(f"/World/Looks/SDGBall{i}", (1, 0.5, 0))
    UsdShade.MaterialBindingAPI.Apply(P(path)).Bind(m, UsdShade.Tokens.strongerThanDescendants)
    SPHERES.append((P(path), sh))
SIMREADY = {}
for name in R["balls"]["simready_diameter_mm"]:
    P(f"/World/Balls/{name}").SetActive(True)
    SIMREADY[name] = P(f"/World/Balls/{name}")
# Toys from the playroom's scatter, minus excluded ones; the wooden ball and rings are look-alikes.
TOYS = {p.GetName(): (p, p.GetAttribute("xformOp:translate").Get()[2])
        for p in P("/World/Toys").GetChildren() if p.GetName() not in R["toys"]["exclude"]}
LOOKALIKES = {p.GetName(): (p, p.GetAttribute("xformOp:translate").Get()[2])
              for p in P("/World/Distractors").GetChildren()}
PERSON = P("/World/Person")
PLAY_MAT = P("/World/Room/Rug")
FLOOR = P("/World/Floor")
# The floor slab ships instanced, and USD ignores a material bound above an instance. Turn it off here, in the session layer only.
P("/World/Floor/Geometry/floor_01_obj_00").SetInstanceable(False)
FLOOR_MATS = {n: mdl_material(f"/World/Looks/SDGFloor{i}", n) for i, n in enumerate(R["floor"]["materials"])}
WALL = UsdShade.Shader(P("/World/Looks/RoomWall/Shader"))
DOME = UsdLux.DomeLight(P("/World/DomeLight"))
SUN = UsdLux.DistantLight(P("/World/SunLight"))
LAMP = UsdLux.SphereLight(P("/World/Room/FloorLamp/Bulb"))




def wait_until_loaded(timeout_s=300):
    """The playroom streams its assets from the web. Wait until every object we move has geometry,
    or frame 412 rendered alone can miss a toy that frame 412 in a long run had."""
    cache = UsdGeom.BBoxCache(0, ["default", "render"])
    watch = [p for p, _ in list(TOYS.values()) + list(LOOKALIKES.values())] + list(SIMREADY.values()) \
        + [PERSON] + [c for c in P("/World/Room").GetChildren()]
    t0, quiet = time.time(), 0
    while time.time() - t0 < timeout_s:
        app.update()
        cache.Clear()
        empty = [p.GetName() for p in watch if cache.ComputeWorldBound(p).GetRange().IsEmpty()]
        quiet = quiet + 1 if not empty and ctx.get_stage_loading_status()[2] == 0 else 0
        if quiet >= 30:
            return
    # Rendering now would save frames with objects missing, and a re-render would not match them.
    app.close()
    raise SystemExit(f"[generate] still loading after {timeout_s} s: {empty}. Check your connection "
                     "(the playroom's SimReady assets come from huggingface.co) and run again.")


wait_until_loaded()

# ---------------------------------------------------------------- helpers the randomizers share
def stream(name, frame):
    """The random stream for one randomizer on one frame. Lighting's base is seed + 1000."""
    base = args.seed + {"camera": 0, "balls": 100, "toys": 200, "person": 300, "floor": 400, "lighting": 1000}[name]
    return random.Random(f"{base}:{frame}")


def log_uniform(rng, lo, hi):
    return math.exp(rng.uniform(math.log(lo), math.log(hi)))


def inside_room(x, y):
    return abs(x) < ROOM and abs(y) < ROOM


def in_view_vertically(dist, height):
    """Is a point on the floor at this distance inside the camera's vertical field of view?"""
    below = math.degrees(math.atan2(F["camera"]["height_m"] - height, dist))   # degrees below the horizon
    return abs(below + F["camera"]["pitch_deg"]) < 0.85 * VFOV / 2


def floor_spot(rng, d_lo, d_hi, spread, height=None, avoid=(), log=True, tries=30):
    """A floor point in front of the camera: distance d, bearing within +-spread x half the HFOV."""
    c = F["camera"]
    for _ in range(tries):
        d = log_uniform(rng, d_lo, d_hi) if log else rng.uniform(d_lo, d_hi)
        a = math.radians(c["yaw_deg"] + rng.uniform(-1, 1) * spread * HFOV / 2)
        x, y = c["x"] + d * math.cos(a), c["y"] + d * math.sin(a)
        ok = inside_room(x, y) and all((x - u) ** 2 + (y - v) ** 2 > 0.2 ** 2 for u, v in avoid)
        if ok and (height is None or in_view_vertically(d, height)):
            return x, y, d
    return x, y, d   # gave up: keep the last try (stats.py shows how often that matters)


# ---------------------------------------------------------------- the randomizers, one per concern
# Each one draws its values from its own stream, sets the stage, and returns what it drew.
def randomize_camera(rng):
    r = R["camera"]
    v = {"x": rng.uniform(*r["spot_m"]), "y": rng.uniform(*r["spot_m"]), "yaw_deg": rng.uniform(-180, 180),
         "height_m": rng.uniform(*r["height_m"]), "pitch_deg": rng.uniform(*r["pitch_deg"]),
         "roll_deg": rng.uniform(*r["roll_deg"])}
    x = UsdGeom.Xformable(cam)
    x.ClearXformOpOrder()
    x.AddTranslateOp().Set(Gf.Vec3d(v["x"], v["y"], v["height_m"]))
    x.AddRotateZOp().Set(v["yaw_deg"])                           # turn to face yaw
    x.AddRotateYOp().Set(-v["pitch_deg"])                        # tilt down (pitch < 0)
    x.AddRotateXOp().Set(v["roll_deg"])                          # lean
    x.AddRotateZOp(opSuffix="look").Set(-90.0)                   # a USD camera looks down -Z;
    x.AddRotateXOp(opSuffix="look").Set(90.0)                    # these two make it look along +X
    return v


def randomize_balls(rng):
    r = R["balls"]
    counts, weights = r["count"], r["count_weights"]
    if args.min_balls:
        counts, weights = zip(*[(c, w) for c, w in zip(counts, weights) if c >= 1])
    n = rng.choices(counts, weights)[0]
    for p, _ in SPHERES:
        park(p)
    for p in SIMREADY.values():
        park(p)
    balls, spots = [], []
    free_simready = list(SIMREADY)
    for i in range(n):
        if rng.random() < r["sphere_prob"] or not free_simready:
            p, shader = SPHERES[i]
            diam = rng.uniform(*r["diameter_mm"])
            colour = rng.choice(sorted(r["colours"]))
            x, y, d = floor_spot(rng, *r["distance_m"], spread=0.85, height=diam / 2000, avoid=spots)
            UsdGeom.Sphere(p).GetRadiusAttr().Set(diam / 2000)
            rad = diam / 2000
            UsdGeom.Sphere(p).GetExtentAttr().Set([Gf.Vec3f(-rad), Gf.Vec3f(rad)])
            shader.GetInput("diffuseColor").Set(Gf.Vec3f(*r["colours"][colour]))
            set_xform(p, (x, y, rad))
            balls.append({"type": "sphere", "diameter_mm": round(diam, 1), "colour": colour})
        else:
            name = rng.choice(free_simready)
            free_simready.remove(name)
            diam = r["simready_diameter_mm"][name]
            x, y, d = floor_spot(rng, *r["distance_m"], spread=0.85, height=diam / 2000, avoid=spots)
            set_xform(SIMREADY[name], (x, y, 0.0), rng.uniform(0, 360))
            balls.append({"type": name, "diameter_mm": diam})
        balls[-1].update(distance_m=round(d, 3), x=round(x, 3), y=round(y, 3))
        spots.append((x, y))
    F["ball_spots"] = spots          # toys and the person keep clear of the balls
    return {"count": n, "list": balls}


def randomize_toys(rng):
    r = R["toys"]
    for p, _ in list(TOYS.values()) + list(LOOKALIKES.values()):
        park(p)
    toys = rng.sample(sorted(TOYS), rng.randint(*r["count"]))
    lookalikes = [n for n in sorted(LOOKALIKES) if rng.random() < r["lookalike_prob"]]
    for n in toys + lookalikes:
        p, z = TOYS.get(n) or LOOKALIKES[n]
        x, y, _ = floor_spot(rng, *r["distance_m"], spread=1.6, avoid=F["ball_spots"], log=False)
        set_xform(p, (x, y, z), rng.uniform(0, 360))
    return {"count": len(toys), "names": toys, "lookalikes": lookalikes}


def randomize_person(rng):
    r = R["person"]
    present = rng.random() < r["prob"]
    v = {"present": present}
    if present:
        x, y, d = floor_spot(rng, *r["distance_m"], spread=1.2, avoid=F["ball_spots"])
        set_xform(PERSON, (x, y, 0.0), rng.uniform(0, 360))
        v.update(distance_m=round(d, 3))
    else:
        park(PERSON)
    return v


def randomize_floor(rng):
    r = R["floor"]
    name = rng.choice(r["materials"])
    UsdShade.MaterialBindingAPI.Apply(FLOOR).Bind(FLOOR_MATS[name], UsdShade.Tokens.strongerThanDescendants)
    mat = rng.random() < r["play_mat_prob"]
    if mat:
        set_xform(PLAY_MAT, (0.9, 0.0, 0.002))
    else:
        park(PLAY_MAT)
    UsdGeom.Xformable(PLAY_MAT).AddScaleOp().Set(Gf.Vec3f(1, 1, 0.004))   # the mat's own thickness
    wall = rng.choice(sorted(r["wall_colours"]))
    WALL.GetInput("diffuseColor").Set(Gf.Vec3f(*r["wall_colours"][wall]))
    return {"material": name, "play_mat": mat, "wall": wall}


def kelvin_rgb(k):
    """Approximate color of a light at temperature k (Kelvin)."""
    k /= 100.0
    r = 255 if k <= 66 else 329.7 * (k - 60) ** -0.1332
    g = 99.47 * math.log(k) - 161.12 if k <= 66 else 288.12 * (k - 60) ** -0.0755
    b = 255 if k >= 66 else (0 if k <= 19 else 138.52 * math.log(k - 10) - 305.04)
    return Gf.Vec3f(*[max(0, min(255, c)) / 255 for c in (r, g, b)])


def randomize_lighting(rng):
    r = R["lighting"][args.lighting]
    v = {"mode": args.lighting,
         "dome_intensity": rng.uniform(*r["dome_intensity"]), "dome_kelvin": rng.uniform(*r["dome_kelvin"]),
         "sun_on": rng.random() < r.get("sun_on_prob", 0.0),
         "lamp_on": rng.random() < r.get("lamp_on_prob", 0.0)}
    DOME.GetIntensityAttr().Set(v["dome_intensity"])
    DOME.GetColorAttr().Set(kelvin_rgb(v["dome_kelvin"]))
    if v["sun_on"]:
        v.update(sun_intensity=rng.uniform(*r["sun_intensity"]), sun_kelvin=rng.uniform(*r["sun_kelvin"]),
                 sun_tilt_deg=rng.uniform(*r["sun_tilt_deg"]), sun_azimuth_deg=rng.uniform(0, 360))
        SUN.GetIntensityAttr().Set(v["sun_intensity"])
        SUN.GetColorAttr().Set(kelvin_rgb(v["sun_kelvin"]))
        SUN.GetPrim().GetAttribute("xformOp:rotateXYZ").Set(Gf.Vec3f(v["sun_tilt_deg"], 0, v["sun_azimuth_deg"]))
    else:
        SUN.GetIntensityAttr().Set(0.0)
    if v["lamp_on"]:
        v.update(lamp_intensity=rng.uniform(*r["lamp_intensity"]), lamp_kelvin=rng.uniform(*r["lamp_kelvin"]))
        LAMP.GetIntensityAttr().Set(v["lamp_intensity"])
        LAMP.GetColorAttr().Set(kelvin_rgb(v["lamp_kelvin"]))
    else:
        LAMP.GetIntensityAttr().Set(0.0)
    return {k: round(x, 2) if isinstance(x, float) else x for k, x in v.items()}


def randomize(frame):
    """One frame: call every randomizer in a fixed order. Lesson 03 reads them one STEP at a time."""
    global F
    F = {}
    order = ["camera", "balls", "toys", "person", "floor", "lighting"]
    if args.swap_order:                         # lesson 03: does frame 0 stay the same?
        order[2], order[3] = order[3], order[2]
    for name in order:
        if name == "camera":
            F["camera"] = randomize_camera(stream("camera", frame))        # STEP 3: camera height and pitch
        elif name == "balls":
            F["balls"] = randomize_balls(stream("balls", frame))           # STEP 1: ball placement and size
        elif name == "toys":
            F["toys"] = randomize_toys(stream("toys", frame))              # STEP 2: toys
        elif name == "person":
            F["person"] = randomize_person(stream("person", frame))        # STEP 2: the person
        elif name == "floor":
            F["floor"] = randomize_floor(stream("floor", frame))           # STEP 4: floor
        elif name == "lighting":
            F["lighting"] = randomize_lighting(stream("lighting", frame))  # STEP 4: lighting
    F.pop("ball_spots", None)
    F["camera"] = {k: round(x, 3) for k, x in F["camera"].items()}
    return F


# ---------------------------------------------------------------- render
rp = rep.create.render_product(str(cam.GetPath()), tuple(args.size))
writer = rep.writers.get("BasicWriter")
writer.initialize(output_dir=OUT, rgb=True, bounding_box_2d_tight=True, semantic_types=["class"], frame_padding=6)
writer.attach([rp], trigger=None)       # we decide when a frame is saved (writer.schedule_write)
rep.orchestrator.set_capture_on_play(False)

# Warm-up, not saved: compile every floor material and render a few frames, so frame K looks the
# same whatever --start is (the first frames of a run otherwise show gray placeholder materials).
for name in FLOOR_MATS:
    UsdShade.MaterialBindingAPI.Apply(FLOOR).Bind(FLOOR_MATS[name], UsdShade.Tokens.strongerThanDescendants)
    for _ in range(5):
        rep.orchestrator.step(rt_subframes=args.subframes, delta_time=0.0)
for _ in range(60):
    app.update()                       # shader compiles finish in the background

def set_grain(amount):
    """Film grain from the renderer's own post-process: it is added in the sim camera, before the image is saved."""
    st = carb.settings.get_settings()
    st.set("/rtx/post/tvNoise/enabled", amount > 0)
    st.set("/rtx/post/tvNoise/enableFilmGrain", True)
    st.set("/rtx/post/tvNoise/grainAmount", float(amount))
    st.set("/rtx/post/tvNoise/grainSize", 1.0)
    for k in ("Scanlines", "Vignetting", "GhostFlickering", "RandomSplotches", "VerticalLines",
              "WaveDistortion", "ScrollBug", "VignettingFlickering"):
        st.set(f"/rtx/post/tvNoise/enable{k}", False)       # we want grain only, not the other TV effects


GRAIN = [float(v) for v in args.grain.split(",")]
params = open(os.path.join(OUT, "params.jsonl"), "w")
meta = open(os.path.join(OUT, "meta.jsonl"), "w") if args.meta else None
t0 = time.time()
for i in range(args.n):
    frame = args.start + i
    values = randomize(frame)
    grain = GRAIN[0] if len(GRAIN) == 1 else random.Random(f"{args.seed}-grain-{frame}").uniform(*GRAIN)
    set_grain(grain)
    values["grain"] = round(grain, 4)
    rep.orchestrator.step(rt_subframes=1, delta_time=0.0)       # settle step: labels catch up with the moves
    writer.schedule_write()
    rep.orchestrator.step(rt_subframes=args.subframes, delta_time=0.0)
    params.write(json.dumps({"frame": frame, "seed": args.seed, "image": f"rgb_{frame:06d}.png", **values}) + "\n")
    if meta:      # the true camera pose and object positions, for checks that compare estimates with truth
        M = UsdGeom.Xformable(cam).ComputeLocalToWorldTransform(0)
        balls = [{"c": [b["x"], b["y"], b["diameter_mm"] / 2000], "r": b["diameter_mm"] / 2000, "exact": b["type"] == "sphere"}
                 for b in values["balls"]["list"]]
        feet = PERSON.GetAttribute("xformOp:translate").Get() if values["person"]["present"] else None
        meta.write(json.dumps({"image_id": frame, "file_name": f"{frame:06d}.jpg", "W": args.size[0], "H": args.size[1],
                               "hfov_deg": round(HFOV, 2), "cam_to_world_usd": [list(M.GetRow(k)) for k in range(4)],
                               "balls": balls, "people": [{"feet": [feet[0], feet[1], 0.0]}] if feet else []}) + "\n")
    if i % 25 == 0:
        print(f"[generate] frame {frame}  {time.time() - t0:.0f} s", flush=True)
params.close()
if meta:
    meta.close()
rep.orchestrator.wait_until_complete()
elapsed = time.time() - t0

# BasicWriter numbers its files 0, 1, 2 ... in every run. Rename them to the frame index (--start + i).
if args.start:
    for f in sorted(os.listdir(OUT), reverse=True):
        stem, ext = os.path.splitext(f)
        if f not in ("params.jsonl", "meta.jsonl") and stem[-6:].isdigit():
            new = f"{stem[:-6]}{args.start + int(stem[-6:]):06d}{ext}"
            os.rename(os.path.join(OUT, f), os.path.join(OUT, new))
print(f"[generate] wrote {args.n} frames to {OUT} in {elapsed:.0f} s ({elapsed / max(1, args.n):.2f} s/frame)", flush=True)
app.close()
