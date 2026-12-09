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

"""The walking person for sim_demo.py --walker.

One Isaac Sim character (default F_Business_02, the person from the playroom) walks a closed loop of waypoints.
The character plays an animation graph with two clips, an idle and an in-place walk, blended by a `Walk` variable.
Every tick we place the character's root ourselves:

  * the walk clip advances by DT * v / VNAT, so its planted foot moves back at exactly the root speed (a slow walk
    is the natural walk clip played slower, so the stride stays a stride and doesn't turn into a shuffle);
  * the root moves forward by the clip's foot speed, and a stance-foot lock corrects it so the planted foot stays
    where it touched down, which keeps the feet from sliding;
  * the person starts and stops only when both feet are under the body (a "crossing"), so a stop never freezes a
    foot in mid-air.

The path is a NavMesh path per leg, followed with a lookahead point and a 1.5 rad/s turn-rate limit. Each leg is split
into sub-legs of at most 1.2 m with 1 s stops, and the person stands for 2 s at each waypoint. sim_demo.py publishes
the root (pelvis) position and heading as the person's truth on /sim/person.

The animation extensions must start before the stage opens (sim_demo.py does that), or the character never registers.
Characters and animation clips come from the Isaac Sim asset root by URL; nothing is copied.
"""
from __future__ import annotations

import math

import numpy as np

DEFAULT_WAYPOINTS = "1.8,0.0;1.4,-1.2;-1.0,-0.7;-1.0,1.0;0.6,1.4"


def parse_waypoints(s):
    pts = [tuple(float(v) for v in p.split(",")) for p in s.split(";") if p.strip()]
    assert len(pts) >= 2 and all(len(p) == 2 for p in pts), f"bad --walker-waypoints {s!r}"
    return np.array(pts)


def enable_extensions(app):
    import carb
    import isaacsim.core.experimental.utils.app as app_utils
    for ext in ("omni.anim.navigation.bundle", "omni.anim.graph.bundle"):
        app_utils.enable_extension(ext)
    for _ in range(10):
        app.update()
    # We tick the graph ourselves (Character.update), so the walk cycle's rate and phase follow the root.
    carb.settings.get_settings().set("/animGraph/manualUpdate", True)


def bake_navmesh(app, stage, wp, log=print):
    """NavMesh over the 6 x 6 m room (plus the /World/WalkerGround walk surface); checks the waypoint loop is connected."""
    import carb
    import omni.anim.navigation.core as nav
    import omni.kit.commands
    from pxr import Gf, Sdf, UsdGeom
    # NavMesh over the 6 x 6 m room
    omni.kit.commands.execute("CreateNavMeshVolumeCommand", parent_prim_path=Sdf.Path("/World"), volume_type=0)
    vol = [p for p in stage.Traverse() if "NavMesh" in p.GetTypeName()][0]
    vx = UsdGeom.Xformable(vol)
    vx.ClearXformOpOrder()
    vx.AddTranslateOp().Set(Gf.Vec3d(0, 0, 0.5))
    vx.AddScaleOp().Set(Gf.Vec3f(6.0, 6.0, 2.0))
    ground = UsdGeom.Mesh.Define(stage, "/World/WalkerGround")
    ground.CreatePointsAttr([(-3, -3, -0.002), (3, -3, -0.002), (3, 3, -0.002), (-3, 3, -0.002)])
    ground.CreateFaceVertexCountsAttr([4])
    ground.CreateFaceVertexIndicesAttr([0, 1, 2, 3])
    ground.CreateExtentAttr([(-3, -3, -0.002), (3, 3, -0.002)])
    for _ in range(10):
        app.update()
    inav = nav.acquire_interface()
    inav.start_navmesh_baking_and_wait()
    for _ in range(30):
        app.update()
    nm = inav.get_navmesh()
    n = len(wp)
    for i in range(n):
        a, b = wp[i], wp[(i + 1) % n]
        pth = nm.query_shortest_path(start_pos=carb.Float3(a[0], a[1], 0.0), end_pos=carb.Float3(b[0], b[1], 0.0))
        pts = pth.get_points() if pth else []
        if not pts or np.hypot(pts[-1][0] - b[0], pts[-1][1] - b[1]) > 0.2:
            raise SystemExit(f"[walker] NavMesh has no path from waypoint {i} {tuple(a)} to {tuple(b)}")
    log(f"walker: navmesh ready, loop of {n} waypoints is connected")
    return nm


WALK_CLIP = "stand_walk_loop_in_place"   # Isaac/People/Animations: 2.667 s loop, 4 steps of 0.667 s, in place
IDLE_CLIP = "stand_idle_loop"
VNAT = 0.94          # m/s: stance-foot speed of the in-place walk clip at rate 1 (probe: -0.94 m/s, F_Business_02)
STEP_T = 2.6667 / 4  # clip s per step; the feet pass each other ("crossing", swing foot mid-air) once per step
CROSS0 = 0.6593      # graph s (mod STEP_T) of a crossing, from the probe's clip-phase fit; refined online
ZROOT = 0.87         # m: set_world_transform places the Pelvis; at 0.87 the stance toe rests ~4 cm up (= on the floor)
FOOT_Z0, TOE_Z0 = 0.081, 0.044   # m: lowest ankle / toe joint height in the walk cycle at ZROOT (probe)
LEFT_GT = 0.98      # graph time (mod 2*STEP_T) of left heel strike: the left foot is the stance foot for the next STEP_T
LIFT_T = 0.13        # clip s before a crossing where the swing foot is highest (~12 cm): walk blends in there
GJ = {"LeftFoot": "L_Foot", "RightFoot": "R_Foot", "LeftToeBase": "L_ToeBase", "RightToeBase": "R_ToeBase"}


def author_walk_graph(stage, prim="/World/Walker", character="F_Business_02", root_path="/World/WalkerAnim"):
    """Character at `prim` (referenced by URL) with an AnimationGraph Blend(idle, in-place walk) by variable 'Walk'.
    The graph runs on the HumanMotionLibrary skeleton; omni.anim.graph retargets it to the character. Returns the SkelRoot path."""
    from isaacsim.storage.native import get_assets_root_path
    from pxr import Sdf, Usd, UsdGeom
    root = get_assets_root_path()
    UsdGeom.Xform.Define(stage, root_path)
    src = stage.DefinePrim(f"{root_path}/SrcSkel", "Skeleton")
    src.GetReferences().AddReference(f"{root}/Isaac/People/MotionLibrary/HumanMotionLibrary.usd", "/HumanMotionLibrary/Skeleton")
    UsdGeom.Imageable(src).MakeInvisible()
    clips = {}
    for n in (IDLE_CLIP, WALK_CLIP):
        p = stage.DefinePrim(f"{root_path}/Clips/{n}")
        p.GetPayloads().AddPayload(f"{root}/Isaac/People/Animations/{n}.skelanim.usd")
        try:
            p.ApplyAPI("AnimationSkelBindingAPI")
            p.CreateRelationship("animationSkelBinding:sourceSkeleton").SetTargets([src.GetPath()])
        except Exception:
            pass
        clips[n] = p
    G = f"{root_path}/Graph"
    g = stage.DefinePrim(G, "AnimationGraph")
    g.CreateRelationship("skel:skeleton").SetTargets([src.GetPath()])
    g.CreateAttribute("anim:graph:variable:Walk", Sdf.ValueTypeNames.Float).Set(0.0)
    ci = stage.DefinePrim(f"{G}/Idle", "AnimationClip")
    ci.CreateRelationship("inputs:animationSource").SetTargets([clips[IDLE_CLIP].GetPath()])
    cw = stage.DefinePrim(f"{G}/WalkLoop", "AnimationClip")
    cw.CreateRelationship("inputs:animationSource").SetTargets([clips[WALK_CLIP].GetPath()])
    rv = stage.DefinePrim(f"{G}/WalkVar", "ReadVariable")
    rv.CreateAttribute("inputs:variableName", Sdf.ValueTypeNames.Token).Set("Walk")
    bl = stage.DefinePrim(f"{G}/Blend", "Blend")
    bl.CreateRelationship("inputs:blendWeight").SetTargets([rv.GetPath()])
    bl.CreateRelationship("inputs:pose0").SetTargets([ci.GetPath()])
    bl.CreateRelationship("inputs:pose1").SetTargets([cw.GetPath()])
    g.CreateRelationship("inputs:pose").SetTargets([bl.GetPath()])
    ch = stage.DefinePrim(prim, "Xform")
    ch.GetReferences().AddReference(f"{root}/Isaac/People/Characters/{character}/{character}.usd")
    sr = [p for p in Usd.PrimRange(ch) if p.GetTypeName() == "SkelRoot"][0]
    sr.ApplyAPI("AnimationGraphAPI")
    sr.CreateRelationship("animationGraph").SetTargets([Sdf.Path(G)])
    sr.CreateAttribute("anim:graph:variable:Walk", Sdf.ValueTypeNames.Float).Set(0.0)
    return str(sr.GetPath())


def _wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


class AnimGraphWalker:
    """The person: an AnimationGraph character whose root we place every tick (see the module docstring)."""

    def __init__(self, app, stage, waypoints, speed=0.5, pause_s=2.0, character="F_Business_02", log=print,
                 prim="/World/Walker", leg_max=1.2, step_pause=1.0, accel=0.5, yaw_rate=1.5,
                 lookahead=0.45, ramp_s=0.35, lock_gain=0.85, lift_t=0.0, turn_w=0.99, ramp_v=0.15, **_ignored):
        import carb
        from pxr import UsdGeom
        self.app, self.stage, self.log, self.carb = app, stage, log, carb
        self.wp, self.speed, self.pause_s = np.asarray(waypoints, float), float(speed), float(pause_s)
        self.leg_max, self.step_pause, self.accel = float(leg_max), float(step_pause), float(accel)
        self.yaw_rate, self.lookahead, self.ramp_s = float(yaw_rate), float(lookahead), float(ramp_s)
        self.lock_gain = float(lock_gain)
        self.lift_t, self.turn_w, self.ramp_v = float(lift_t), float(turn_w), float(ramp_v)
        self.mpu = UsdGeom.GetStageMetersPerUnit(stage) or 1.0
        if abs(self.mpu - 1.0) > 1e-6:
            log(f"walker: WARNING stage metersPerUnit {self.mpu}; the AnimGraph walker assumes 1.0")
        self.nm = bake_navmesh(app, stage, self.wp, log)
        self.skel = author_walk_graph(stage, prim, character)
        for _ in range(20):
            app.update()
        try:
            import isaacsim.core.experimental.utils.semantics as semantics_utils
            semantics_utils.add_labels(stage.GetPrimAtPath(prim), labels="person", taxonomy="class")
        except Exception as e:
            log(f"walker: no semantic label ({e})")
        # pose: root (Pelvis xy) and heading (rad, 0 = +x); start at waypoint 0 facing waypoint 1
        self.p = self.wp[0].copy()
        d = self.wp[1 % len(self.wp)] - self.wp[0]
        self.h = math.atan2(d[1], d[0])
        self.agent = self.c = None
        self.state, self.sub, self.i, self.t_state = "WAIT", "", 0, 0.0
        self.w, self.rate, self.gt, self.cross0 = 0.0, 0.0, 0.0, CROSS0
        self.z, self.gt_stop, self.t_walk = ZROOT, 0.0, 0.0
        self.v = 0.0                    # commanded walking speed (m/s, = rate * VNAT at full walk weight)
        self.stance, self.anchor, self.anchor_j, self.sep_prev = None, None, None, None
        self.path, self.s_path, self.tgt = None, 0.0, None
        self.hist = []
        self.legs, self.arrivals, self.sublegs, self.crossings = 0, 0, 0, 0
        self.feet = None
        log(f"walker: {character} at {prim} on an AnimationGraph ({IDLE_CLIP} / {WALK_CLIP}), speed {speed} m/s, "
            f"pause {pause_s} s, legs <= {leg_max} m with {step_pause} s stops")

    # ------------------------------------------------------------------ runtime
    def try_ready(self):
        if self.c is None:
            import omni.anim.graph.core as ag
            self.c = ag.get_character(self.skel)
            if self.c is not None:
                self.agent = self.c
                self.c.set_variable("Walk", 0.0)
                self._set_root()
                self.c.update(0.02)
                self.log("walker: AnimGraph character ready")
            else:
                self._nready = getattr(self, "_nready", 0) + 1
                if self._nready in (5, 100):
                    pr = self.stage.GetPrimAtPath(self.skel)
                    self.log(f"walker: no AnimGraph character yet at {self.skel}: valid {pr.IsValid()} type "
                             f"{pr.GetTypeName()} apis {pr.GetAppliedSchemas()} instance-proxy {pr.IsInstanceProxy()} "
                             f"edit target {self.stage.GetEditTarget().GetLayer().identifier}")
        return self.c is not None

    def xy(self):
        return self.p.copy()

    def yaw(self):
        return self.h

    def _set_root(self):
        q = (math.cos((self.h + math.pi / 2) / 2), math.sin((self.h + math.pi / 2) / 2))   # faces -Y in asset space
        self.c.set_world_transform(self.carb.Float3(float(self.p[0]), float(self.p[1]), float(self.z)),
                                   self.carb.Float4(0.0, 0.0, float(q[1]), float(q[0])))

    def _read_feet(self):
        out = {}
        for k, n in GJ.items():
            pp, rr = self.carb.Float3(0, 0, 0), self.carb.Float4(0, 0, 0, 1)
            self.c.get_joint_transform(n, pp, rr)
            out[k] = np.array([pp[0], pp[1], pp[2]])
        return out

    def hold(self, t=None):
        """Before the walk starts (sim_demo's --walker-start): stand and play the idle clip."""
        if self.c is not None:
            self._set_root()
            self._advance(1.0)

    def _advance(self, rate):
        self.c.set_variable("Walk", float(self.w))
        self.c.update(0.02 * rate)
        self.gt += 0.02 * rate

    # path ---------------------------------------------------------------
    def _nav_path(self, a, b):
        pth = self.nm.query_shortest_path(start_pos=self.carb.Float3(a[0], a[1], 0.0), end_pos=self.carb.Float3(b[0], b[1], 0.0))
        pts = [np.array([q[0], q[1]]) for q in (pth.get_points() if pth else [])]
        if len(pts) < 2:
            pts = [np.asarray(a, float), np.asarray(b, float)]
        pts[0] = np.asarray(a, float)
        return pts

    def _sub_target(self, goal):
        pts = self._nav_path(self.p, goal)
        seg = [np.linalg.norm(b - a) for a, b in zip(pts[:-1], pts[1:])]
        total = sum(seg)
        n = int(math.ceil(total / self.leg_max - 0.15)) if self.leg_max > 0 else 1
        if n <= 1:
            return np.asarray(goal, float)
        d = total / n
        for a, b, l in zip(pts[:-1], pts[1:], seg):
            if d <= l:
                return a + (b - a) * (d / max(l, 1e-9))
            d -= l
        return np.asarray(goal, float)

    def at_waypoint(self):
        return self.tgt is None or np.linalg.norm(self.tgt - self.wp[self.i]) < 1e-3

    def _go(self, t):
        tgt = self.wp[self.i]
        if self.leg_max > 0:
            tgt = self._sub_target(tgt)
        self.tgt = np.asarray(tgt, float)
        self.path = self._nav_path(self.p, self.tgt)
        self.cum = np.concatenate([[0.0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(self.path[:-1], self.path[1:])])])
        self.s_path = 0.0
        self.state, self.sub, self.t_state = "WALK", "SYNC", t

    def _project(self):
        """Arc length of the root's projection on the path (searched forward from the last one)."""
        best = (1e9, self.s_path)
        for k, (a, b) in enumerate(zip(self.path[:-1], self.path[1:])):
            if self.cum[k + 1] < self.s_path - 0.05:
                continue
            ab = b - a
            L2 = float(ab @ ab)
            u = 0.0 if L2 < 1e-12 else min(1.0, max(0.0, float((self.p - a) @ ab) / L2))
            q = a + u * ab
            dd = float(np.linalg.norm(self.p - q))
            if dd < best[0] - 1e-9:
                best = (dd, self.cum[k] + u * math.sqrt(L2))
        self.s_path = max(self.s_path, best[1])
        return self.s_path

    def _point_at(self, s):
        s = min(max(s, 0.0), self.cum[-1])
        k = int(np.searchsorted(self.cum, s, side="right") - 1)
        k = min(k, len(self.path) - 2)
        L = self.cum[k + 1] - self.cum[k]
        return self.path[k] + (self.path[k + 1] - self.path[k]) * ((s - self.cum[k]) / L if L > 1e-9 else 0.0)

    def _clip_to_cross(self):
        """Graph (clip) seconds until the next feet crossing."""
        return (self.cross0 - self.gt) % STEP_T

    # stance foot lock -----------------------------------------------------
    @staticmethod
    def _lowest(F, side):
        """(joint, height above the walking floor) of the lower of a foot's ankle and toe joints."""
        a, b = F[side + "Foot"][2] - FOOT_Z0, F[side + "ToeBase"][2] - TOE_Z0
        return (side + "Foot", a) if a <= b else (side + "ToeBase", b)

    def _lock(self, F):
        """Stance-foot lock: move the root so the planted joint stays where it touched down. Blend ramps, speed
        changes, turns and the clip's pelvis sway then become root motion instead of foot skate. The stance foot is
        the lower one (2 mm hysteresis); no hand-over while blending out to the stop."""
        jl, hl = self._lowest(F, "Left")
        jr, hr = self._lowest(F, "Right")
        low_side, low_j, low_h = ("Left", jl, hl) if hl <= hr else ("Right", jr, hr)
        if self.anchor is None:
            self.stance, self.anchor_j, self.anchor = low_side, low_j, F[low_j][:2].copy()
        else:
            cur_j, cur_h = self._lowest(F, self.stance)
            if low_side != self.stance and low_h < cur_h - 0.002 and self.sub not in ("RAMPIN", "RAMPOUT"):
                self.stance, self.anchor_j, self.anchor = low_side, low_j, F[low_j][:2].copy()
            elif cur_j != self.anchor_j:          # heel -> toe roll of the same foot: re-anchor on the toe
                self.anchor_j, self.anchor = cur_j, F[cur_j][:2].copy()
        err = self.anchor - F[self.anchor_j][:2]
        n = float(np.linalg.norm(err))
        if n > 0.02:                              # never jump the root more than 2 cm in a tick
            err = err * (0.02 / n)
        self.p = self.p + self.lock_gain * err

    def _stop_plan(self, d_rem):
        """In CRUISE: commit to stopping at the next feet crossing if it is the crossing nearest the target (stops
        only happen at crossings, where both feet are under the body and the swing foot sets down into the idle pose)."""
        Ls = VNAT * STEP_T
        d_next = VNAT * self._clip_to_cross()
        need = self.v * self.v / (2 * self.accel) * 0.6
        cands = [d_next + k * Ls for k in range(6) if d_next + k * Ls >= need]
        best = min(cands, key=lambda d: abs(d - d_rem))
        return best == cands[0] and (d_next >= need), d_next

    def step(self, t):
        """Advance at sim time t (after the app update that rendered the last pose); returns (xy, yaw, v_xy)."""
        DT = 0.02
        F = self._read_feet()
        fwd = np.array([math.cos(self.h), math.sin(self.h)])
        # feet crossing (sep along the heading changes sign) at full walk weight: refine the clip-phase estimate
        sep = float((F["LeftFoot"][:2] - F["RightFoot"][:2]) @ fwd)
        if self.w > 0.99 and self.rate > 0.05 and self.sep_prev is not None and sep * self.sep_prev < 0 \
                and abs(sep - self.sep_prev) < 0.3:
            fr = abs(self.sep_prev) / (abs(self.sep_prev) + abs(sep))
            gt_c = self.gt - self.rate * DT * (1 + (1 - fr))     # joints lag the update by a tick
            self.cross0 = gt_c % STEP_T
            self.crossings += 1
        self.sep_prev = sep
        if self.w > 0.0 or (self.sub == "RAMPIN" and self.anchor is not None):
            self._lock(F)
        else:
            self.stance = self.anchor = self.anchor_j = None
        self.hist = (self.hist + [(t, self.p.copy())])[-6:]

        rate = 1.0                       # standing: real-time idle clip
        if self.state == "WAIT":
            self.i = 1 % len(self.wp)
            self._go(t)
        if self.state == "WALK":
            s = self._project()
            d_rem = max(0.0, self.cum[-1] - s)
            look = self._point_at(s + self.lookahead)
            if np.linalg.norm(look - self.p) < 0.1:
                look = self.tgt
            dh = look - self.p
            herr = _wrap(math.atan2(dh[1], dh[0]) - self.h) if np.linalg.norm(dh) > 0.05 else 0.0
            if self.sub == "SYNC":       # stand until the walk clip (running underneath) is LIFT_T before a crossing
                to_lift = (self._clip_to_cross() - self.lift_t) % STEP_T
                if to_lift <= 1.0 * DT + 1e-6:
                    rate = to_lift / DT
                    self.sub, self.v = "RAMPIN", 0.0
                    self.t_walk = t
                    # anchor the clip's stance foot at the coming crossing where it stands in the idle pose now
                    side = "Left" if (self.gt + to_lift + self.lift_t - LEFT_GT) % (2 * STEP_T) < STEP_T else "Right"
                    j = self._lowest(F, side)[0]
                    self.stance, self.anchor_j, self.anchor = side, j, F[j][:2].copy()
            elif self.sub in ("RAMPIN", "CRUISE"):
                vmax = self.speed * max(0.35, math.cos(min(abs(herr), math.pi / 2)))
                self.v = min(vmax, self.v + self.accel * DT) if self.v < vmax else max(vmax, self.v - self.accel * DT)
                if self.sub == "RAMPIN":
                    # the swing foot lifts while the pose blends in from idle, the clip creeping forward
                    self.v = min(self.ramp_v, self.v + self.accel * DT)
                    self.w = min(1.0, self.w + DT / self.ramp_s)
                    if self.w >= 1.0:
                        self.sub = "CRUISE"
                else:
                    go, d_next = self._stop_plan(d_rem)
                    if go:
                        self.sub, self.gt_stop = "BRAKE", self.gt + self._clip_to_cross()
                        self.log(f"walker: t={t:.1f} stop planned in {d_next:.2f} m, {d_rem:.2f} m to the target")
                rate = self.v / VNAT
            if self.sub == "BRAKE":
                r = self.gt_stop - self.gt
                self.v = max(0.1, min(self.speed, self.v + self.accel * DT, math.sqrt(2 * self.accel * max(VNAT * r, 0.0))))
                rate = self.v / VNAT
                if r <= rate * DT + 1e-6:
                    rate = max(r, 0.0) / DT
                    self.sub = "RAMPOUT"
            elif self.sub == "RAMPOUT":
                rate = 0.0
                self.v = 0.0
                self.w = max(0.0, self.w - DT / self.ramp_s)
            if self.sub in ("CRUISE", "BRAKE") or (self.sub == "RAMPIN" and self.w >= self.turn_w):
                # heading: rate-limited toward the lookahead point, pivoting the root about the planted joint
                dpsi = max(-self.yaw_rate * DT, min(self.yaw_rate * DT, herr))
                if self.anchor is not None:
                    cz, sz = math.cos(dpsi), math.sin(dpsi)
                    r_ = self.p - self.anchor
                    self.p = self.anchor + np.array([cz * r_[0] - sz * r_[1], sz * r_[0] + cz * r_[1]])
                self.h = _wrap(self.h + dpsi)
                fwd = np.array([math.cos(self.h), math.sin(self.h)])
            if self.sub in ("RAMPIN", "CRUISE", "BRAKE", "RAMPOUT"):
                # feed-forward: the clip moves the stance foot back VNAT per clip second (the lock trims the rest)
                self.p = self.p + fwd * (self.w * rate * VNAT * DT)
            if self.sub == "RAMPOUT" and self.w <= 0.0:
                off = float(np.linalg.norm(self.tgt - self.p))
                if self.at_waypoint():
                    self.arrivals += 1
                    self.log(f"walker: t={t:.1f} arrived wp {self.i} {self.p.round(2).tolist()} (leg {t - self.t_state:.1f} s, {off:.2f} m off)")
                    self.state = "PAUSE"
                else:
                    self.sublegs += 1
                    self.state = "STEP"
                self.sub, self.t_state = "", t
        elif self.state == "STEP" and t - self.t_state >= self.step_pause:
            self._go(t)
        elif self.state == "PAUSE" and t - self.t_state >= self.pause_s:
            self.i = (self.i + 1) % len(self.wp)
            self.legs += 1
            self._go(t)
        self.rate = rate
        self._set_root()
        self._advance(rate)
        (t0, p0), (t1, p1) = self.hist[0], self.hist[-1]
        vel = (p1 - p0) / (t1 - t0) if t1 > t0 else np.zeros(2)
        return self.p.copy(), self.h, vel