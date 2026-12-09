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

"""Full ROS 2 demo, sim side: the learner's Microduck in Authoring's playroom, everything else over ROS 2.

Run from the Isaac Sim folder:
    ./python.sh ~/microduck/sil/sim_demo.py --scene ~/microduck/sil/sil-02-start.usda --seed 0 --out ~/microduck/sil/runs/gt_0

Scene: the Authoring playroom (Ball120 active, person at (1.8, 0)),
learner duck ~/microduck/robot-import/my_microduck.usda (build_my_microduck.py writes it; gains set in code: KP, KD below). PhysX 200 Hz, one app update = 4 steps = 20 ms.

Publishes (sim time, use_sim_time:=true everywhere)
  /clock                          every tick (50 Hz)
  /imu                            sensor_msgs/Imu, frame trunk_base: orientation + angular velocity (body frame)
  /joint_states                   sensor_msgs/JointState, all 14 joints by name (position, velocity)
  /tf                             odom -> base_footprint (sim truth, stand-in for leg odometry) and
                                  base_footprint -> head_camera_optical, every tick
  /duck/head_camera/image_raw     sensor_msgs/Image rgb8 640x360, 10 Hz, stamped with the tick it was rendered at
  /duck/head_camera/camera_info   K from the USD camera (HFOV 62 deg: fx = fy = 532.6, cx 320, cy 180)
  /sim/ball, /sim/person          geometry_msgs/PointStamped in odom: TRUTH, for the gt stand-in and delivery_check only
                                  (with --walker, /sim/person follows the walking person)
Subscribes
  /joint_command                  sensor_msgs/JointState (absolute position targets by name) from policy_runner
  /delivery_check/result          std_msgs/String (JSON): when it arrives the sim exits (2 s later with --record)

Lockstep: after publishing tick k the sim waits (wall clock, up to --cmd-timeout) for the /joint_command
stamped with tick k, then applies it for the next 4 physics steps. That is the timing the policy was trained with
(obs at k -> action held over the next 20 ms). Without lockstep the sim ran free on the wall clock and the OmniGraph Articulation
Controller applied whatever command had arrived, so the action was 1 tick late on ~all ticks and sometimes 0 or 2
ticks late (wall-clock jitter), and IMU and joint_states could come from different ticks.
--action-delay N (physics steps) delays the new target inside the next update (actuator latency; default 4).

--walker (following a person): the standing person is replaced by a character that walks a loop of waypoints
(sim_walker.py). The duck starts 1.4 m behind the first waypoint, and the trace gets the person's truth (px, py, pstate).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

from isaacsim import SimulationApp

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument("--scene", default=os.path.expanduser("~/microduck/sil/sil-02-start.usda"))
ap.add_argument("--duck-usd", default=os.path.expanduser("~/microduck/robot-import/my_microduck.usda"))
ap.add_argument("--ball", default="120", choices=["70", "120"])
ap.add_argument("--seed", type=int, default=0, help="seeded duck/ball placement (the same placement for every run of a seed); -1 = scene as authored")
ap.add_argument("--walk-test", action="store_true", help="open 60 m floor, everything else hidden: for 30 s walk tests")
ap.add_argument("--seconds", type=float, default=150.0, help="sim seconds before giving up")
ap.add_argument("--cam-hz", type=float, default=10.0)
ap.add_argument("--no-camera", action="store_true", help="don't render or publish the head camera (gt sweeps)")
ap.add_argument("--action-delay", type=int, default=4,
                help="physics steps (5 ms) before a new target is applied (4 = one control tick). The walker was trained with a random actuator delay of 3 to 6 physics steps; 4 is the default; 0 also works but the ball game kicks less often")
ap.add_argument("--cmd-timeout", type=float, default=1.0, help="wall s to wait for each tick's /joint_command")
ap.add_argument("--det-timeout", type=float, default=3.0,
                help="wall s to wait for /detections of each published frame (only if a detector publishes it)")
ap.add_argument("--wait-runner", type=float, default=300.0, help="wall s to wait for the runner before playing")
ap.add_argument("--ball-damp", type=float, default=0.5)
ap.add_argument("--friction", type=float, default=1.0,
                help="static and dynamic friction of the open plane in --walk-test, plane combine mode multiply with a 1.0 duck material, so it is the foot contact's friction (the walker trained on 0.5-1.3)")
ap.add_argument("--record", default="", help="frames dir: 1280x720 chase camera at 25 fps (+ annotated head cam inset)")
ap.add_argument("--dim", action="store_true", help="dim, warm evening light (the dim_warm and dim_new_floors_blur sets of the Generating Synthetic Data module)")
ap.add_argument("--walker", action="store_true", help="a walking person on a waypoint loop instead of the standing one (see sim_walker.py)")
ap.add_argument("--walker-speed", type=float, default=0.45, help="m/s while the person walks")
ap.add_argument("--walker-pause", type=float, default=2.0, help="s the person stands at each waypoint")
ap.add_argument("--walker-waypoints", default="", help="'x,y;x,y;...' loop in odom meters (default: sim_walker.DEFAULT_WAYPOINTS)")
ap.add_argument("--walker-character", default="F_Business_02", help="folder under Isaac/People/Characters/")
ap.add_argument("--walker-start", type=float, default=2.0, help="sim s before the person sets off (the duck settles first)")
ap.add_argument("--engine", default="physx", choices=["physx", "newton"], help="physics backend")
ap.add_argument("--out", required=True)
ap.add_argument("--gui", action="store_true")
args, _ = ap.parse_known_args()

_extra = [f"--/exts/isaacsim.core.simulation_manager/default_engine={args.engine}"]
if args.engine == "newton":   # Newton is an optional extension pair
    _extra += ["--enable", "isaacsim.physics.newton", "--enable", "isaacsim.physics.newton.tensors"]
simulation_app = SimulationApp({"headless": not args.gui, "extra_args": _extra})

import numpy as np  # noqa: E402
import omni.timeline  # noqa: E402
import omni.usd  # noqa: E402
from isaacsim.core.experimental.prims import Articulation, RigidPrim  # noqa: E402
from isaacsim.core.experimental.utils.app import enable_extension  # noqa: E402
from isaacsim.core.rendering_manager import RenderingManager  # noqa: E402
from isaacsim.core.simulation_manager import SimulationEvent, SimulationManager  # noqa: E402
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics  # noqa: E402

enable_extension("isaacsim.ros2.bridge")
simulation_app.update()
import rclpy  # noqa: E402  (Isaac Sim's bundled Jazzy rclpy)
from geometry_msgs.msg import PointStamped, TransformStamped  # noqa: E402
from rclpy.qos import HistoryPolicy, QoSProfile, ReliabilityPolicy  # noqa: E402
from rosgraph_msgs.msg import Clock  # noqa: E402
from sensor_msgs.msg import CameraInfo, Image, Imu, JointState  # noqa: E402
from std_msgs.msg import String  # noqa: E402
from tf2_msgs.msg import TFMessage  # noqa: E402

PHYSICS_DT, DECIMATION, SPAWN_Z = 0.005, 4, 0.12
CTRL_DT = PHYSICS_DT * DECIMATION
KP, KD, MAX_TAU = 0.5544140, 0.0530107, 0.9599   # BAM XL330 servo model, linearized
DUCK_ROOT = "/World/Duck/Geometry/trunk_base"
HEAD_CAM = DUCK_ROOT + "/neck/neck_pitch/yaw_roll_motion/jaw_soft/head_camera/Camera"
BALL = "/World/Ball70" if args.ball == "70" else "/World/Ball120"
R_BALL = 0.035 if args.ball == "70" else 0.06
CAM_W, CAM_H = 640, 360
DEFAULT = {"left_hip_yaw": 0.0, "left_hip_roll": -0.08726646, "left_hip_pitch": -0.457924, "left_knee": -0.004940,
           "left_ankle": 0.452984, "neck_pitch": 0.34906585, "head_pitch": 0.34906585, "head_yaw": 0.0, "head_roll": 0.0,
           "right_hip_yaw": 0.0, "right_hip_roll": 0.08726646, "right_hip_pitch": 0.457924, "right_knee": 0.004940,
           "right_ankle": -0.452984}
os.makedirs(args.out, exist_ok=True)


def log(*a):
    print("DEMO|", *a, flush=True)


# ---------------------------------------------------------------- scene
if args.walker:
    # The animation extensions only register characters on stages opened after they start.
    sys.path.insert(0, HERE)
    import sim_walker
    sim_walker.enable_extensions(simulation_app)
ctx = omni.usd.get_context()
ctx.open_stage(args.scene)
for _ in range(10):
    simulation_app.update()
stage = ctx.get_stage()
# sil-02-start.usda layers the Authoring playroom in and used to carry no stage units, so the stage opened Y-up in
# centimeters and the scene's 9.81 gravity became 0.098 m/s^2. Force the units the physics expects.
UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
UsdGeom.SetStageMetersPerUnit(stage, 1.0)
# The playroom references the duck as ../../robot-import/my_microduck.usda, which is ~/microduck/robot-import/my_microduck.usda
# when the scene sits under ~/microduck/. Point it at --duck-usd if the scene references a different file (in memory
# only). sil-02-start.usda layers the playroom in as a sublayer, so /World/Duck has no spec in the root layer: use the
# first layer that has one.
spec = next((l.GetPrimAtPath("/World/Duck") for l in stage.GetLayerStack() if l.GetPrimAtPath("/World/Duck")), None)
refs = list(spec.referenceList.prependedItems) if spec else []
scene_dir = os.path.dirname(os.path.abspath(spec.layer.identifier)) if spec else ""
if any(r.assetPath.endswith("my_microduck.usda") and
       os.path.abspath(os.path.join(scene_dir, r.assetPath)) != os.path.abspath(args.duck_usd) for r in refs):
    spec.referenceList.prependedItems = [Sdf.Reference(args.duck_usd) if r.assetPath.endswith("my_microduck.usda") else r
                                         for r in refs]
for _ in range(20):
    simulation_app.update()
assert stage.GetPrimAtPath(HEAD_CAM).IsValid(), f"duck not loaded from {args.duck_usd}"
stage.GetPrimAtPath("/World/Ball70").SetActive(args.ball == "70")
stage.GetPrimAtPath("/World/Ball120").SetActive(args.ball == "120")
if args.walk_test:      # walk test: open floor (the playroom is 6 m across; 30 s at 0.3 m/s is 9 m)
    for c in stage.GetPrimAtPath("/World").GetChildren():
        if c.GetName() not in ("Duck", "Ball120", "Ball70") and not c.IsA(UsdGeom.Camera) and "Light" not in c.GetTypeName() \
                and c.GetTypeName() != "PhysicsScene":      # the scene sets 200 Hz and gravity: hiding it stops the sim
            c.SetActive(False)
FLOOR_OK = (not args.walk_test) and any(p.HasAPI(UsdPhysics.CollisionAPI) for p in Usd.PrimRange(stage.GetPrimAtPath("/World/Floor"),
                                                                       Usd.TraverseInstanceProxies()))
if not FLOOR_OK:   # SimReady floor comes from Hugging Face (429s seen): plain plane, same friction
    from isaacsim.core.experimental.materials import RigidBodyMaterial
    from isaacsim.core.experimental.objects import GroundPlane
    GroundPlane("/World/FallbackGround", sizes=60.0 if args.walk_test else 6.0).apply_physics_materials(RigidBodyMaterial(
        "/FallbackLooks/GroundMat", static_frictions=args.friction if args.walk_test else 1.0,
        dynamic_frictions=args.friction if args.walk_test else 1.0, restitutions=0.05))
    if args.walk_test:
        # The duck has no physics material, so PhysX averaged the plane's friction with its default material.
        # Give the duck a 1.0 material and the plane combine mode "multiply" (Isaac Lab's terrain convention), so the
        # foot contact's friction is exactly --friction.
        from pxr import UsdShade
        if args.engine == "physx":   # combine mode is a PhysX schema; Newton has none, so there the duck material = --friction instead
            stage.GetPrimAtPath("/FallbackLooks/GroundMat").ApplyAPI("PhysxMaterialAPI")
            stage.GetPrimAtPath("/FallbackLooks/GroundMat").CreateAttribute("physxMaterial:frictionCombineMode", Sdf.ValueTypeNames.Token).Set("multiply")
        dm = UsdShade.Material.Define(stage, "/FallbackLooks/DuckMat")
        dma = UsdPhysics.MaterialAPI.Apply(dm.GetPrim())
        mu = 1.0 if args.engine == "physx" else args.friction   # same contact friction on both: 1.0 * F (multiply) or F
        dma.CreateStaticFrictionAttr().Set(mu); dma.CreateDynamicFrictionAttr().Set(mu); dma.CreateRestitutionAttr().Set(0.0)
        # the colliders sit inside instanceable prims, so bind once at the duck root: descendants inherit it
        UsdShade.MaterialBindingAPI.Apply(stage.GetPrimAtPath("/World/Duck")).Bind(dm, UsdShade.Tokens.weakerThanDescendants, "physics")
        foot = next((p for p in Usd.PrimRange(stage.GetPrimAtPath("/World/Duck"), Usd.TraverseInstanceProxies())
                     if p.HasAPI(UsdPhysics.CollisionAPI) and "foot" in str(p.GetPath()).lower()), None)
        bound = UsdShade.MaterialBindingAPI(foot).ComputeBoundMaterial("physics")[0].GetPath() if foot else None
        log(f"walk-test friction {args.friction} (multiply with duck 1.0): {foot.GetPath() if foot else 'no foot collider'} -> {bound}")
log("simready floor loaded:", FLOOR_OK)
if args.dim:
    # Evening light, the same values as the "shifted" lighting mode of the Generating Synthetic Data datasets (mid-range):
    # dome 120 at 2600 K, sun 150 at 2000 K, the window's daylight panel at 150, the lamp as authored.
    def kelvin_rgb(k):
        k /= 100.0
        r = 255 if k <= 66 else 329.7 * (k - 60) ** -0.1332
        g = 99.47 * math.log(k) - 161.12 if k <= 66 else 288.12 * (k - 60) ** -0.0755
        b = 255 if k >= 66 else (0 if k <= 19 else 138.52 * math.log(k - 10) - 305.04)
        return Gf.Vec3f(*(max(0, min(255, v)) / 255 for v in (r, g, b)))
    from pxr import UsdLux  # noqa: E402
    for path, inten, kel in (("/World/DomeLight", 120.0, 2600), ("/World/SunLight", 150.0, 2000)):
        L = UsdLux.LightAPI(stage.GetPrimAtPath(path))
        L.GetIntensityAttr().Set(inten)
        L.CreateColorAttr().Set(kelvin_rgb(kel))
    for prim in stage.Traverse():
        if prim.GetName() == "Daylight" and prim.HasAPI(UsdLux.LightAPI):
            UsdLux.LightAPI(prim).GetIntensityAttr().Set(150.0)
    log("dim lighting: dome 120 @2600K, sun 150 @2000K, window 150, lamp as authored")
walker = None
if args.walker:
    sys.path.insert(0, HERE)
    import sim_walker
    stage.GetPrimAtPath("/World/Person").SetActive(False)      # the walking person replaces the standing one
    # Move the loose props the loop runs through (before the NavMesh bakes): the wood ball sits on one leg and the
    # yellow ring in a corner, and a duck that cuts the corner trips on them.
    for _n, _xy in (("WoodBall", (-2.0, 2.3)), ("RingYellow", (-1.6, 2.4)), ("RingRed", (-2.4, 2.4))):
        _p = stage.GetPrimAtPath(f"/World/Distractors/{_n}")
        if _p.IsValid():
            _t = _p.GetAttribute("xformOp:translate").Get()
            _p.GetAttribute("xformOp:translate").Set(Gf.Vec3d(_xy[0], _xy[1], _t[2]))
    WAYPOINTS = sim_walker.parse_waypoints(args.walker_waypoints or sim_walker.DEFAULT_WAYPOINTS)
    walker = sim_walker.AnimGraphWalker(simulation_app, stage, WAYPOINTS, args.walker_speed, args.walker_pause,
                                        character=args.walker_character, log=lambda *a: log(*a))
PERSON = WAYPOINTS[0].copy() if args.walker else np.array([1.8, 0.0]) if args.walk_test else np.array(UsdGeom.Xformable(stage.GetPrimAtPath("/World/Person")).ComputeLocalToWorldTransform(0)
                  .ExtractTranslation())[:2]
if args.engine == "physx":   # PhysX-only: sleep thresholds (Newton has no sleeping); ApplyAPI by name, so no PhysxSchema import
    stage.GetPrimAtPath(DUCK_ROOT).ApplyAPI("PhysxArticulationAPI")
    stage.GetPrimAtPath(BALL).ApplyAPI("PhysxRigidBodyAPI")
    Articulation(DUCK_ROOT).set_sleep_thresholds([0.0])
    RigidPrim(BALL).set_sleep_thresholds([0.0])
if args.ball_damp >= 0:   # 0 sets zero damping (a ball that never stops); < 0 keeps the scene's value
    # no experimental API for body damping; plain attribute, needed by PhysX. Untested whether Newton honors it
    for a in ("physxRigidBody:linearDamping", "physxRigidBody:angularDamping"):
        stage.GetPrimAtPath(BALL).CreateAttribute(a, Sdf.ValueTypeNames.Float).Set(args.ball_damp)
# Newton steps on the GPU; PhysX stays on the CPU (the duck is too small for the GPU pipeline to pay off)
SimulationManager.set_physics_sim_device("cpu" if args.engine == "physx" else "cuda:0")
SimulationManager.setup_simulation(dt=PHYSICS_DT)
RenderingManager.set_dt(CTRL_DT)

# ---------------------------------------------------------------- cameras
rep = None
if not args.no_camera or args.record:
    import omni.replicator.core as rep
cam_prim = stage.GetPrimAtPath(HEAD_CAM)
link = cam_prim.GetParent()
while not link.HasAPI(UsdPhysics.RigidBodyAPI):        # the rigid body the camera rides on (jaw_soft)
    link = link.GetParent()
xc = UsdGeom.XformCache()
T_LINK_CAM = np.array(xc.GetLocalToWorldTransform(cam_prim) * xc.GetLocalToWorldTransform(link).GetInverse()).T
T_LINK_CAM[:3, :3] /= np.linalg.norm(T_LINK_CAM[:3, :3], axis=0)
ucam = UsdGeom.Camera(cam_prim)
FX = CAM_W * ucam.GetFocalLengthAttr().Get() / ucam.GetHorizontalApertureAttr().Get()
K = [FX, 0.0, CAM_W / 2, 0.0, FX, CAM_H / 2, 0.0, 0.0, 1.0]
if not args.no_camera:
    head_rp = rep.create.render_product(HEAD_CAM, (CAM_W, CAM_H))
    head_rgb = rep.AnnotatorRegistry.get_annotator("rgb")
    head_rgb.attach([head_rp])
log(f"head camera {CAM_W}x{CAM_H} fx {FX:.1f} on {link.GetPath()}, {'off' if args.no_camera else f'{args.cam_hz:g} Hz'}")
if args.record:
    from PIL import Image as PILImage
    os.makedirs(args.record, exist_ok=True)
    rcam = UsdGeom.Camera.Define(stage, "/World/DemoChaseCam")
    rcam.CreateFocalLengthAttr(18.0)
    rcam.CreateClippingRangeAttr(Gf.Vec2f(0.01, 1000.0))
    rcam_xf = UsdGeom.XformCommonAPI(rcam.GetPrim())
    rec_rp = rep.create.render_product("/World/DemoChaseCam", (1280, 720))
    rec_rgb = rep.AnnotatorRegistry.get_annotator("rgb")
    rec_rgb.attach([rec_rp])


def aim_record(focus):
    """Side-on view from -y at the middle of duck / ball / person, pitched down."""
    fx_, fy_ = focus
    eye = np.array([fx_ - 0.3, fy_ - 1.9, 0.95])
    d = np.array([fx_, fy_, 0.1]) - eye
    yaw = math.degrees(math.atan2(d[1], d[0]))
    pitch = math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))
    rcam_xf.SetTranslate(Gf.Vec3d(*eye.tolist()))
    rcam_xf.SetRotate(Gf.Vec3f(90.0 + pitch, 0.0, yaw - 90.0), UsdGeom.XformCommonAPI.RotationOrderXYZ)


# ---------------------------------------------------------------- ROS 2
rclpy.init()
node = rclpy.create_node("sim_demo")
rel = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE, history=HistoryPolicy.KEEP_LAST)
pub_clock = node.create_publisher(Clock, "/clock", 10)
pub_imu = node.create_publisher(Imu, "/imu", rel)
pub_js = node.create_publisher(JointState, "/joint_states", rel)
pub_tf = node.create_publisher(TFMessage, "/tf", 100)
pub_img = node.create_publisher(Image, "/duck/head_camera/image_raw", 2)
pub_info = node.create_publisher(CameraInfo, "/duck/head_camera/camera_info", 2)
pub_ball = node.create_publisher(PointStamped, "/sim/ball", 10)
pub_person = node.create_publisher(PointStamped, "/sim/person", 10)
inbox = {"cmd": None, "result": None, "annot": None, "det_stamps": set()}


def on_cmd(m):
    inbox["cmd"] = m


def on_result(m):
    inbox["result"] = m.data


def on_annot(m):
    inbox["annot"] = m


node.create_subscription(JointState, "/joint_command", on_cmd, rel)
# Detector sync: frame_done.py relays each processed frame's /detections header as std_msgs/Header.
from std_msgs.msg import Header  # noqa: E402
node.create_subscription(Header, "/perception/frame_done",
                         lambda m: inbox["det_stamps"].add((m.stamp.sec, m.stamp.nanosec)), 10)
if args.record:
    node.create_subscription(Image, "/perception/image_annotated", on_annot, 2)
node.create_subscription(String, "/delivery_check/result", on_result, 10)


def stamp_of(t):
    from builtin_interfaces.msg import Time as T
    s = int(math.floor(t))
    return T(sec=s, nanosec=int(round((t - s) * 1e9)) % 1000000000)


def quat_to_rot(wxyz):
    w, x, y, z = wxyz
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def rot_to_quat_xyzw(Rm):
    tr = np.trace(Rm)
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2
        return ((Rm[2, 1] - Rm[1, 2]) / s, (Rm[0, 2] - Rm[2, 0]) / s, (Rm[1, 0] - Rm[0, 1]) / s, 0.25 * s)
    i = int(np.argmax(np.diag(Rm)))
    j, k = (i + 1) % 3, (i + 2) % 3
    s = math.sqrt(1.0 + Rm[i, i] - Rm[j, j] - Rm[k, k]) * 2
    q = [0.0, 0.0, 0.0]
    q[i] = 0.25 * s
    q[j] = (Rm[j, i] + Rm[i, j]) / s
    q[k] = (Rm[k, i] + Rm[i, k]) / s
    return (q[0], q[1], q[2], (Rm[k, j] - Rm[j, k]) / s)


def tf_msg(stamp, parent, child, Rm, p):
    tr = TransformStamped()
    tr.header.stamp, tr.header.frame_id, tr.child_frame_id = stamp, parent, child
    tr.transform.translation.x, tr.transform.translation.y, tr.transform.translation.z = (float(v) for v in p)
    (tr.transform.rotation.x, tr.transform.rotation.y, tr.transform.rotation.z,
     tr.transform.rotation.w) = (float(v) for v in rot_to_quat_xyzw(Rm))
    return tr


# ---------------------------------------------------------------- articulation + placement
timeline = omni.timeline.get_timeline_interface()
pending = {"queue": [], "step": 0}     # --action-delay: (physics step to apply at, target)


def on_pre_step(dt, context):
    """--action-delay N: a target received after physics step k is applied before step k + N (0 = at once)."""
    q = pending["queue"]
    while q and q[0][0] <= pending["step"]:
        robot.set_dof_position_targets(q.pop(0)[1][None])
    pending["step"] += 1


cb = SimulationManager.register_callback(on_pre_step, SimulationEvent.PHYSICS_PRE_STEP)
timeline.play()
simulation_app.update()
robot = Articulation(DUCK_ROOT)
ball = RigidPrim(BALL)
head_link = RigidPrim(str(link.GetPath()))
DOF = list(robot.dof_names)
ndof = len(DOF)
robot.set_dof_gains(stiffnesses=np.full((1, ndof), KP), dampings=np.full((1, ndof), KD))
robot.set_dof_max_efforts(np.full((1, ndof), MAX_TAU))
Q0 = np.array([DEFAULT[n] for n in DOF], np.float32)
if args.walk_test:      # lockstep is deterministic: perturb the start pose (+-0.05 rad) so 5 takes are 5 samples
    Q0 = Q0 + np.random.default_rng(700 + args.seed).uniform(-0.05, 0.05, ndof).astype(np.float32)


def placement(seed):
    """Seeded start: clear lane (toys stay out of x -1.7..2.4, |y| < 0.7)."""
    rng = np.random.default_rng(1000 + seed)
    while True:
        duck = np.array([rng.uniform(-1.2, -0.5), rng.uniform(-0.45, 0.45)])
        b = np.array([rng.uniform(-0.2, 0.8), rng.uniform(-0.45, 0.45)])
        if np.linalg.norm(b - duck) > 0.4 and np.linalg.norm(PERSON - b) > 1.0:
            break
    return duck, rng.uniform(-math.pi / 2, math.pi / 2), b


if args.walker:         # following: the duck starts 1.4 m behind the person's first waypoint, facing it; ball parked in a corner
    wr = np.random.default_rng(900 + max(args.seed, 0))
    duck0 = np.array([PERSON[0] - 1.4 + wr.uniform(-0.2, 0.2), PERSON[1] + wr.uniform(-0.2, 0.2)])
    yaw0 = math.atan2(PERSON[1] - duck0[1], PERSON[0] - duck0[0]) + float(wr.uniform(-0.3, 0.3))
    b0 = np.array([-2.2, 1.5])
elif args.walk_test:      # 30 s straight walks on the open plane, ball parked behind; seed varies yaw + joint start
    wr = np.random.default_rng(500 + args.seed)
    duck0, yaw0, b0 = np.array([0.0, 0.0]), float(wr.uniform(-0.3, 0.3)), np.array([-3.0, 3.0])
elif args.seed >= 0:
    duck0, yaw0, b0 = placement(args.seed)
else:
    duck0, yaw0, b0 = np.array([0.0, 0.0]), 0.0, np.array([0.5, 0.0])


def reset():
    robot.set_world_poses(positions=np.array([[duck0[0], duck0[1], SPAWN_Z]]),
                          orientations=np.array([[math.cos(yaw0 / 2), 0.0, 0.0, math.sin(yaw0 / 2)]]))
    robot.set_velocities(np.zeros((1, 3)), np.zeros((1, 3)))
    robot.set_dof_positions(Q0[None])
    robot.set_dof_velocities(np.zeros((1, ndof)))
    robot.set_dof_position_targets(Q0[None])
    ball.set_world_poses(positions=np.array([[b0[0], b0[1], R_BALL]]), orientations=np.array([[1.0, 0, 0, 0]]))
    ball.set_velocities(np.zeros((1, 3)), np.zeros((1, 3)))


# Wait for the runner before the duck has to stand (the default pose without a policy falls in ~1 s).
t_wait = time.time()
reset()
timeline.pause()
while (node.count_subscribers("/joint_states") < 1 or node.count_subscribers("/imu") < 1) and \
        time.time() - t_wait < args.wait_runner:
    rclpy.spin_once(node, timeout_sec=0.1)
    simulation_app.update()
if node.count_subscribers("/joint_states") < 1:
    log("no policy runner on /joint_states: giving up")
    rclpy.try_shutdown()
    simulation_app.close()
    raise SystemExit(2)
log(f"runner subscribed after {time.time() - t_wait:.1f} s; perception subscribers on image: "
    f"{node.count_subscribers('/duck/head_camera/image_raw')}")
time.sleep(1.0)
timeline.play()
reset()


def read_state():
    pos, quat = robot.get_world_poses()
    lin, ang = robot.get_velocities()
    return (pos.numpy()[0].astype(float), quat_to_rot(quat.numpy()[0].astype(float)), lin.numpy()[0], ang.numpy()[0],
            robot.get_dof_positions().numpy()[0], robot.get_dof_velocities().numpy()[0])


def camera_in_world():
    hp, hq = head_link.get_world_poses()
    T = np.eye(4)
    T[:3, :3], T[:3, 3] = quat_to_rot(hq.numpy()[0].astype(float)), hp.numpy()[0]
    Tc = T @ T_LINK_CAM
    return Tc[:3, :3] @ np.diag([1.0, -1.0, -1.0]), Tc[:3, 3]   # USD camera (-Z fwd, +Y up) -> optical (z fwd, y down)


# ---------------------------------------------------------------- main loop
trace, fell_at, n_frames, n_img = [], None, 0, 0
miss, late_ms, t_done = 0, [], None
det_wait, det_ms, det_miss = None, [], 0
DET_TOPIC = "/perception/frame_done"
cam_every = max(1, int(round(1.0 / (args.cam_hz * CTRL_DT))))
stamps = []            # sim time of each update, for stamping the (2-updates-late) rgb annotator frames
t0_sim = None
wall0 = time.time()
n_ticks = int(args.seconds / CTRL_DT)
t0_stamp = None
pvel = (0.0, 0.0)
for i in range(n_ticks):
    if args.record and trace:
        lg = trace[-1]
        if args.walk_test:      # nothing else is in the open-floor test: follow the duck
            aim_record((lg["x"], lg["y"]))
        else:
            aim_record(((lg["x"] + lg["bx"] + PERSON[0]) / 3, (lg["y"] + lg["by"] + PERSON[1]) / 3))
    simulation_app.update()
    t = SimulationManager.get_simulation_time()
    if t0_sim is None:
        t0_sim = t
    stamps = (stamps + [t])[-4:]
    st = stamp_of(t)
    p, Rb, lin, ang, q, dq = read_state()
    yaw = math.atan2(Rb[1, 0], Rb[0, 0])
    gz = float((Rb.T @ np.array([0.0, 0.0, -1.0]))[2])
    bpos = ball.get_world_poses()[0].numpy()[0]
    bvel = ball.get_velocities()[0].numpy()[0]

    pub_clock.publish(Clock(clock=st))
    # TF: odom -> base_footprint (x, y, yaw of trunk_base on the floor), base_footprint -> head_camera_optical
    Rbf = np.array([[math.cos(yaw), -math.sin(yaw), 0.0], [math.sin(yaw), math.cos(yaw), 0.0], [0.0, 0.0, 1.0]])
    pbf = np.array([p[0], p[1], 0.0])
    Rc, pc = camera_in_world()
    pub_tf.publish(TFMessage(transforms=[tf_msg(st, "odom", "base_footprint", Rbf, pbf),
                                         tf_msg(st, "base_footprint", "head_camera_optical", Rbf.T @ Rc, Rbf.T @ (pc - pbf))]))
    now = float(st.sec + st.nanosec * 1e-9)
    if t0_stamp is None:
        t0_stamp = now
    if walker is not None and walker.try_ready():
        if now - t0_stamp >= args.walker_start or walker.state != "WAIT":
            PERSON, _, pvel = walker.step(now)
        else:
            PERSON = walker.xy()
            walker.hold(now)
    for pub, xyz in ((pub_ball, bpos), (pub_person, (PERSON[0], PERSON[1], 0.0))):
        m = PointStamped()
        m.header.stamp, m.header.frame_id = st, "odom"
        m.point.x, m.point.y, m.point.z = (float(v) for v in xyz)
        pub.publish(m)
    imu = Imu()
    imu.header.stamp, imu.header.frame_id = st, "trunk_base"
    qx, qy, qz, qw = rot_to_quat_xyzw(Rb)
    imu.orientation.x, imu.orientation.y, imu.orientation.z, imu.orientation.w = (float(v) for v in (qx, qy, qz, qw))
    w_b = Rb.T @ ang
    imu.angular_velocity.x, imu.angular_velocity.y, imu.angular_velocity.z = (float(v) for v in w_b)
    a_b = Rb.T @ np.array([0.0, 0.0, 9.81])
    imu.linear_acceleration.x, imu.linear_acceleration.y, imu.linear_acceleration.z = (float(v) for v in a_b)
    pub_imu.publish(imu)
    js = JointState()
    js.header.stamp = st
    js.name, js.position, js.velocity = DOF, q.astype(float).tolist(), dq.astype(float).tolist()
    pub_js.publish(js)

    if not args.no_camera and i % cam_every == 0 and len(stamps) >= 3:
        img = head_rgb.get_data()
        if img is not None and getattr(img, "size", 0):
            a = np.ascontiguousarray(np.asarray(img)[:, :, :3])
            ist = stamp_of(stamps[-3])      # the rgb annotator returns the frame rendered two updates ago
            info = CameraInfo(width=CAM_W, height=CAM_H, distortion_model="plumb_bob", d=[0.0] * 5, k=K,
                              r=[1.0, 0, 0, 0, 1.0, 0, 0, 0, 1.0],
                              p=[K[0], 0.0, K[2], 0.0, 0.0, K[4], K[5], 0.0, 0.0, 0.0, 1.0, 0.0])
            info.header.stamp, info.header.frame_id = ist, "head_camera_optical"
            pub_info.publish(info)
            im = Image(height=CAM_H, width=CAM_W, encoding="rgb8", is_bigendian=0, step=CAM_W * 3, data=a.tobytes())
            im.header.stamp, im.header.frame_id = ist, "head_camera_optical"
            pub_img.publish(im)
            n_img += 1
            det_wait = (ist.sec, ist.nanosec)

    # Lockstep: wait for the command computed from this tick's state, and (detector) for this frame's detections,
    # so perception keeps its 10 Hz in sim time however slow the CPU detector is.
    if det_wait is not None and node.count_publishers(DET_TOPIC) > 0:
        w1 = time.perf_counter()
        while det_wait not in inbox["det_stamps"] and time.perf_counter() - w1 < args.det_timeout:
            rclpy.spin_once(node, timeout_sec=0.005)
        det_ms.append(1e3 * (time.perf_counter() - w1))
        if det_wait not in inbox["det_stamps"]:
            det_miss += 1
            if det_miss <= 3:
                log(f"no detections for frame {det_wait} after {args.det_timeout} s; got {sorted(inbox['det_stamps'])[-3:]}")
        inbox["det_stamps"].clear()
    det_wait = None
    w0 = time.perf_counter()
    got = None
    while time.perf_counter() - w0 < args.cmd_timeout:
        rclpy.spin_once(node, timeout_sec=0.002)
        c = inbox["cmd"]
        if c is not None and c.header.stamp.sec == st.sec and c.header.stamp.nanosec == st.nanosec:
            got = c
            break
    late_ms.append(1e3 * (time.perf_counter() - w0))
    if got is None:
        miss += 1                    # keep the previous target
    else:
        tgt = np.array([got.position[list(got.name).index(n)] if n in got.name else DEFAULT[n] for n in DOF], np.float32)
        if args.action_delay > 0:
            pending["queue"].append((pending["step"] + args.action_delay, tgt))
        else:
            robot.set_dof_position_targets(tgt[None])

    ts = t - t0_sim
    v_body = Rb.T @ lin
    trace.append({"t": round(ts, 3), "x": float(p[0]), "y": float(p[1]), "z": float(p[2]), "yaw": yaw, "gz": gz,
                  "vbx": float(v_body[0]), "vby": float(v_body[1]), "bx": float(bpos[0]), "by": float(bpos[1]),
                  "cmd_ok": got is not None,
                  **({"px": round(float(PERSON[0]), 4), "py": round(float(PERSON[1]), 4),
                      "pvx": round(float(pvel[0]), 4), "pvy": round(float(pvel[1]), 4),
                      "pstate": walker.state if walker.agent is not None else "LOADING"} if walker is not None else {})})
    if fell_at is None and (gz > -0.5 or p[2] < 0.06):
        fell_at = round(ts, 2)
        log(f"FELL at {fell_at} s")
    if args.record and i % 2 == 0:
        img = rec_rgb.get_data()
        if img is not None and getattr(img, "size", 0):
            frame = PILImage.fromarray(np.asarray(img)[:, :, :3])
            a = inbox["annot"]
            if a is not None:
                inset = PILImage.frombytes("RGB", (a.width, a.height), bytes(a.data)).resize((480, 270))
                frame.paste(inset, (1280 - 480 - 16, 16))
            frame.save(os.path.join(args.record, f"f_{n_frames:05d}.png"))
            n_frames += 1
    if inbox["result"] is not None and t_done is None:
        t_done = ts
        log("delivery_check:", inbox["result"])
    # Stop at the result unless recording. The launch is shutting down then, so each extra lockstep tick waits
    # --cmd-timeout for a command that never comes, and a slow tail let the next seed's launch latch onto this clock.
    if t_done is not None and ts - t_done > (2.0 if args.record else 0.0):
        break
    if fell_at is not None and ts - fell_at > 2.0 and not args.walk_test:
        break
    if not simulation_app.is_running():
        break

wall = time.time() - wall0
walk = [r for r in trace if r["t"] >= 5.0]
dist = float(np.linalg.norm(np.array([trace[-1]["bx"], trace[-1]["by"]]) - PERSON)) if trace else None
lm = np.array(late_ms) if late_ms else np.zeros(1)
result = {"seed": args.seed, "ball": args.ball, "walk_test": args.walk_test, "camera": not args.no_camera,
          "action_delay_steps": args.action_delay, "friction": args.friction if args.walk_test else None, "sim_s": trace[-1]["t"] if trace else 0.0, "wall_s": round(wall, 1),
          "ticks": len(trace), "cmd_missed_ticks": miss, "cmd_wait_ms_p50": round(float(np.percentile(lm, 50)), 2),
          "cmd_wait_ms_p99": round(float(np.percentile(lm, 99)), 2), "images": n_img, "det_frames_waited": len(det_ms), "det_missed": det_miss,
          "det_wait_ms_p50": round(float(np.percentile(det_ms, 50)), 1) if det_ms else None, "fell_at": fell_at,
          "mean_body_vx_after_5s": float(np.mean([r["vbx"] for r in walk])) if walk else None,
          "final_yaw": trace[-1]["yaw"] if trace else None,
          "ball_to_person_m": round(dist, 3) if dist is not None else None,
          "delivery_check": json.loads(inbox["result"]) if inbox["result"] else None,
          "start": {"duck": duck0.round(3).tolist(), "yaw": round(float(yaw0), 3), "ball": b0.round(3).tolist()},
          "simready_floor": FLOOR_OK, "record_frames": n_frames,
          **({"walker": {"speed": args.walker_speed, "pause_s": args.walker_pause, "character": args.walker_character,
                         "waypoints": WAYPOINTS.round(3).tolist(), "arrivals": walker.arrivals, "legs": walker.legs}}
             if walker is not None else {})}
with open(os.path.join(args.out, "result.json"), "w") as f:
    json.dump(result, f, indent=1)
with open(os.path.join(args.out, "trace.json"), "w") as f:
    json.dump(trace, f)
print("RESULT", json.dumps(result), flush=True)
timeline.stop()
SimulationManager.deregister_callback(cb)
node.destroy_node()
rclpy.try_shutdown()
simulation_app.close()
