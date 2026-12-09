#!/usr/bin/env python3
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

"""ball_game: walk to the ball, nudge it toward the person, line up, kick.

One of the demo's three robot nodes (perception, ball_game, policy_runner). Plain rclpy, no Isaac Sim.

In   /ball_estimate, /person_estimate  geometry_msgs/PointStamped in base_footprint, only while seen
                                       (perception:=gt or perception:=detector, same topics)
     /tf                               odom -> base_footprint (where the duck is; the sim publishes it)
Out  /cmd_vel                          geometry_msgs/Twist for policy_runner's walk policy
     /policy_select                    std_msgs/String "walk" | "kick_left" | "kick_right"
     /ball_game/state                  std_msgs/String, JSON: state, kicks, what the game believes

The game logic is a state machine, plus what a camera needs
(SDG 07 plays it with each detector): positions are remembered in odom, the ball is "lost" after 0.5 s without an
estimate while it should be in view (then turn and look), the first person seen 3 times in one place is the
target, and a new ball position > 0.4 m from the old one needs 3 frames that agree.

  approach  walk to a point behind the ball on the ball->person line (detour round the ball if needed)
  align     turn to face along that line
  nudge     short walking pushes along the line, ball centered between the feet
  line_up   near the person: put the ball at (kick_x, +-0.042) in the duck's frame
  kick      policy_select kick_<foot> for kick_s, zero command, then back to walk
  wait      zero command until the ball stops: done, or approach again
"""
import json
import math
import sys

import numpy as np
import rclpy
import rclpy.executors
from geometry_msgs.msg import PointStamped, Twist
from rclpy.node import Node
from rclpy.time import Time
from std_msgs.msg import String
from tf2_ros import Buffer, TransformListener

CTRL_DT = 0.02


def wrap(a):
    return math.atan2(math.sin(a), math.cos(a))


def rot2(yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return np.array([[c, -s], [s, c]])


class Behavior:
    """The ball game, parameters passed in `P`. Inputs: duck xy + yaw, ball xy + speed, person xy."""

    def __init__(self, P, person):
        self.P, self.person = P, person
        self.state, self.t_state, self.kicks, self.sy = "settle", 0.0, 0, None
        self.still, self.wp, self.b0, self.creeps, self.lineups = 0.0, None, None, 0, 0
        self.wp_ball = np.zeros(2)
        self.stage_time = {}
        self.retry = False
        self.turning = False
        self.ball_age = 0.0          # s since the last accepted ball estimate (set by the node)

    def yaw_cmd(self, c, floor=0.15):
        """duck_walk.onnx takes wz as is; yaw_remap:=true feeds sign(c) * (0.33 + |c|/0.6), for walk policies that barely turn below ~1 rad/s."""
        c = float(np.clip(c, -self.P["yaw_cap"], self.P["yaw_cap"]))
        if not (self.P["yaw_remap"] or self.fine()):
            return 0.0 if abs(c) < 0.02 else math.copysign(max(abs(c), floor), c)
        if 0.02 <= abs(c) < floor:
            c = math.copysign(floor, c)
        return 0.0 if abs(c) < 0.02 else math.copysign(0.33 + abs(c) / 0.6, c)

    def fine(self):
        """fine_slot: an optional second walk policy (the runner's "fine" slot) does the line-up; it is fed the remapped yaw."""
        return self.P["fine_slot"] and self.state == "line_up"

    def go(self, s):
        self.state, self.t_state, self.still = s, 0.0, 0.0

    def frame(self, b):
        to_p = self.person - b
        g = to_p / max(np.linalg.norm(to_p), 1e-6)
        return to_p, g, np.array([-g[1], g[0]])

    def step(self, d, yaw, b, bspeed):
        P = self.P
        R, KICK_X, KICK_Y, LEAD = P["ball_radius"], P["kick_x"], P["kick_y"], P["lead"]
        STAGE_FAR, STAGE_NEAR = R + 0.16, R + 0.22
        WIN_X, WIN_Y, ALIGN_TOL = P["win_x"], P["win_y"], 0.12
        self.t_state += CTRL_DT
        self.stage_time[self.state] = self.stage_time.get(self.state, 0.0) + CTRL_DT
        to_p, g, nrm = self.frame(b)
        g_yaw = math.atan2(g[1], g[0])
        bb = rot2(yaw).T @ (b - d)
        near = np.linalg.norm(to_p) < P["kick_dist"]
        s = self.state
        Z = (0.0, 0.0, 0.0)
        W = "walk"
        F = "fine" if P["fine_slot"] else W

        if s == "settle":
            if self.t_state >= 1.0:
                self.go("approach")
            return W, Z

        if s == "approach":
            if self.sy is None:
                self.sy = -1.0 if P["foot"] == "right" else (1.0 if np.dot(d - b, nrm) < 0 else -1.0)
            lat = self.sy * KICK_Y if near else 0.0
            back = (STAGE_NEAR if near else STAGE_FAR) + (0.15 * (1 + self.lineups % 3) if self.retry else 0.0)
            stage = np.clip(b - g * back - nrm * lat, -2.6, 2.6)   # walls at +-3.05 m
            if self.t_state < CTRL_DT * 1.5 or np.linalg.norm(b - self.wp_ball) > 0.15:   # new approach, or ball moved
                self.wp, self.wp_ball = self.detour(d, b, stage, g, R), b.copy()
            if self.wp is not None and np.linalg.norm(self.wp - d) < 0.10:
                self.wp = None
            tgt = stage if self.wp is None else self.wp
            if self.wp is None and np.linalg.norm(stage - d) < 0.07:
                self.retry = False
                self.go("align")
                return W, Z
            if self.t_state > 40.0:
                self.go("approach")
            return W, self.walk_to(d, yaw, tgt)

        if s == "align":
            aim = g_yaw - (self.sy or 0.0) * math.radians(P["kick_aim_deg"]) if near else g_yaw
            yaw_err = wrap(aim - yaw)
            if abs(yaw_err) < ALIGN_TOL or (self.t_state > 3.0 and abs(yaw_err) < 0.3):
                self.still += CTRL_DT
                if self.still >= 0.4:
                    if not near and bb[0] > 0:
                        self.b0 = b.copy()
                        self.go("nudge")
                    elif bb[0] > KICK_X and abs(bb[1]) < 0.10:
                        self.sy = -1.0 if P["foot"] == "right" else (1.0 if bb[1] >= 0 else -1.0)
                        self.creeps = 0
                        self.go("line_up")
                    else:
                        self.lineups += 1
                        self.retry, self.sy = True, None
                        self.go("approach")
                return W, Z
            self.still = 0.0
            if self.t_state > 8.0:
                self.go("approach")
            return W, (0.0, 0.0, self.yaw_cmd(1.2 * yaw_err, floor=0.4))

        if s == "nudge":
            moved = np.linalg.norm(b - self.b0)
            if moved > 0.05 or self.t_state > P["nudge_s"] or bb[0] < -0.02 or abs(bb[1]) > 0.12 or near:
                self.sy = None
                self.go("wait")
                return W, Z
            return W, (P["nudge_vx"], 0.0, self.yaw_cmd(4.0 * bb[1]))

        if s == "line_up":
            ex, ey = bb[0] - KICK_X, bb[1] - self.sy * KICK_Y
            if ex > LEAD and self.still == 0.0 and self.t_state < 6.0:
                return F, (self.slow(ex - LEAD, P["nudge_vx"], P["lu_gain"], P["lu_min"]), 0.0,
                           self.yaw_cmd(float(np.clip(4.0 * ey, -0.5, 0.5))))
            self.still += CTRL_DT
            if self.still < P["settle_s"]:
                return F, Z
            if abs(ex) <= WIN_X and abs(ey) <= WIN_Y:
                self.kicks += 1
                self.go("kick")
                return "kick_" + ("left" if self.sy > 0 else "right"), Z
            self.creeps += 1
            if ex > WIN_X and abs(ey) <= WIN_Y and self.creeps < 3:
                self.go("line_up")
                self.creeps = max(self.creeps, 1)
                return F, Z
            self.lineups += 1
            self.sy, self.retry = None, True
            self.go("approach")
            return F, Z

        if s == "kick":
            if self.t_state >= P["kick_s"]:
                self.sy = None
                self.go("wait")
                return W, Z
            return "kick_" + ("left" if self.sy > 0 else "right"), Z

        if s == "wait":
            # After a kick or nudge the duck is often turned away from the ball (the kick policy swings the body), and
            # the ball has left the camera's view: face along the ball->person line and look before judging.
            if P["look_after"] and self.ball_age > 0.4 and self.t_state < P["look_s"]:
                ye = wrap(g_yaw - yaw)
                self.still = 0.0
                if abs(ye) > 0.1:
                    return W, (0.0, 0.0, self.yaw_cmd(1.2 * ye, floor=0.4))
                return W, Z
            self.still = self.still + CTRL_DT if bspeed < P["still_v"] else 0.0
            if (self.still >= 0.5 and self.t_state > 1.0) or self.t_state > 20.0:
                if np.linalg.norm(to_p) <= P["success_r"] and bspeed < P["still_v"]:
                    self.go("done")
                elif self.kicks >= P["max_kicks"]:
                    self.go("gave_up")
                else:
                    self.go("approach")
            return W, Z
        return W, Z   # done / gave_up: stand

    def walk_to(self, d, yaw, tgt):
        e = tgt - d
        yaw_err = wrap(math.atan2(e[1], e[0]) - yaw)
        # turn in place first; hysteresis (start above 0.6 rad, stop below 0.3) so vx does not flip 0 <-> walk_vx every tick
        lim = 0.3 if self.turning else 0.6
        self.turning = abs(yaw_err) > lim or (np.linalg.norm(e) < 0.2 and abs(yaw_err) > 0.3)
        if self.turning:
            return 0.0, 0.0, self.yaw_cmd(1.2 * yaw_err)
        return self.slow(np.linalg.norm(e), self.P["walk_vx"], self.P["ap_gain"], self.P["ap_min"]), 0.0, self.yaw_cmd(1.2 * yaw_err)

    @staticmethod
    def slow(dist, vmax, gain, vmin):
        """Forward speed that falls with the distance left: gain * dist, kept between vmin and vmax (gain 0: constant vmax)."""
        return vmax if gain <= 0 else float(np.clip(gain * dist, vmin, vmax))

    @staticmethod
    def detour(d, b, target, g, R):
        seg = target - d
        L = np.linalg.norm(seg)
        if L < 1e-6:
            return None
        u = seg / L
        s = float(np.clip(np.dot(b - d, u), 0.0, L))
        if np.linalg.norm(d + u * s - b) > R + 0.15 or s >= L - 1e-6:
            return None
        n = np.array([-g[1], g[0]])
        side = 1.0 if np.dot(d - b, n) >= 0 else -1.0
        return b + side * n * (R + 0.25) - g * (R + 0.05)


class BallGame(Node):
    def __init__(self):
        super().__init__("ball_game")
        defaults = {
            "perception": "gt",          # only changes the "ball at rest" speed (detector estimates are noisier)
            "odom_frame": "odom", "base_frame": "base_footprint",
            "ball_radius": 0.06, "kick_x": -1.0, "kick_dist": 4.0, "kick_s": 1.0, "kick_aim_deg": 6.0,
            "max_kicks": 8, "lead": 0.03, "yaw_cap": 0.45, "nudge_s": 1.5, "nudge_vx": 0.3, "walk_vx": 0.35,
            "success_r": 0.5, "yaw_remap": False, "fine_slot": False, "lost_s": 0.5, "stale_s": 6.0, "stale_r": 0.0, "back_s": 2.5, "win_x": 0.045, "win_y": 0.05, "back_vx": 0.1, "start_after": 1.0, "kick_y": 0.042, "settle_s": 0.8, "foot": "auto", "lu_gain": 0.0, "lu_min": 0.1, "ap_gain": 0.0, "ap_min": 0.12, "cmd_log": "", "look_after": False, "look_s": 5.0,
        }
        for k, v in defaults.items():
            self.declare_parameter(k, v)
        P = {k: self.get_parameter(k).value for k in defaults}
        if P["kick_x"] <= 0:
            P["kick_x"] = 0.055 + P["ball_radius"]   # 70 mm: 0.09 m (Pollen's training); same rear-surface gap
        P["still_v"] = 0.02 if P["perception"] == "gt" else 0.06
        self.P = P
        self.tf = Buffer()
        self.tfl = TransformListener(self.tf, self)
        self.create_subscription(PointStamped, "/ball_estimate", self.on_ball, 10)
        self.create_subscription(PointStamped, "/person_estimate", self.on_person, 10)
        self.pub_cmd = self.create_publisher(Twist, "/cmd_vel", 10)
        self.pub_sel = self.create_publisher(String, "/policy_select", 10)
        self.pub_state = self.create_publisher(String, "/ball_game/state", 10)
        # what the game believes (odom frame)
        self.ball, self.ball_t, self.hist, self.pend = None, -1e9, [], []
        self.person, self.person_t, self.cand = None, -1e9, []
        self.person_xy = np.array([99.0, 99.0])
        self.beh = Behavior(P, self.person_xy)
        self.t0 = None
        self.search_side, self.search_s, self.search_t, self.n = None, 0.0, 0.0, 0
        self.slot = "walk"
        self.dbg = open(P["cmd_log"], "w") if P["cmd_log"] else None
        self.create_timer(CTRL_DT, self.tick)
        self.get_logger().info(f"ball_game: perception={P['perception']} kick_x={P['kick_x']:.3f} yaw_remap={P['yaw_remap']}")

    # ---- estimates -> odom
    def to_odom(self, m):
        try:
            tr = self.tf.lookup_transform(self.P["odom_frame"], m.header.frame_id, Time.from_msg(m.header.stamp))
        except Exception:
            try:
                tr = self.tf.lookup_transform(self.P["odom_frame"], m.header.frame_id, Time())
            except Exception:
                return None
        q, p = tr.transform.rotation, tr.transform.translation
        yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        return np.array([p.x, p.y]) + rot2(yaw) @ np.array([m.point.x, m.point.y])

    def now(self):
        return self.get_clock().now().nanoseconds * 1e-9

    def on_ball(self, m):
        p = self.to_odom(m)
        if p is None:
            return
        t = Time.from_msg(m.header.stamp).nanoseconds * 1e-9
        if self.ball is None:                      # first sighting: 3 frames that agree
            self.pend = [q for q in self.pend if np.linalg.norm(q - p) < 0.2] + [p]
            if len(self.pend) < 3:
                return
        elif np.linalg.norm(p - self.ball) > 0.4:   # a jump
            # Only believe it if the camera could see where the ball was (else the ball is just out of view, e.g.
            # right under the head after a nudge, and this is another ball-like object), and 3 frames agree.
            pose = self.pose_at(m.header.stamp)
            # A belief that stale_s has gone unrefreshed no longer rules out a new sighting (3 frames still agree).
            if pose is not None and t - self.ball_t < self.P["stale_s"] and \
                    not self.expect_ball_visible(*pose, r_min=0.45, half_fov_deg=28.0):
                self.pend = []
                return
            self.pend = [q for q in self.pend if np.linalg.norm(q - p) < 0.2] + [p]
            if len(self.pend) < 3:
                return
        self.pend = []
        self.ball, self.ball_t = p, t
        self.hist = [h for h in self.hist if t - h[0] <= 0.6] + [(t, p)]

    def on_person(self, m):
        p = self.to_odom(m)
        if p is None:
            return
        t = Time.from_msg(m.header.stamp).nanoseconds * 1e-9
        if self.person is None:                     # target: the first person seen 3 times in one place
            self.cand = [c for c in self.cand if np.linalg.norm(c - p) < 0.3] + [p]
            if len(self.cand) >= 3:
                self.person, self.person_t = np.mean(self.cand, axis=0), t
        elif np.linalg.norm(p - self.person) < 0.6:  # same person: smooth; anyone else is not the target
            self.person, self.person_t = 0.7 * self.person + 0.3 * p, t
        if self.person is not None:
            self.person_xy[:] = self.person

    def ball_speed(self, t):
        h = [(tt, p) for tt, p in self.hist if t - tt <= 0.6]
        if len(h) < 3 or t - self.ball_t > self.P["lost_s"]:
            return 0.0
        return float(np.linalg.norm(h[-1][1] - h[0][1]) / max(h[-1][0] - h[0][0], 1e-3))

    def expect_ball_visible(self, d, yaw, r_min=0.6, half_fov_deg=25.0):
        if self.ball is None:
            return False
        v = self.ball - d
        return r_min < np.linalg.norm(v) < 3.5 and abs(wrap(math.atan2(v[1], v[0]) - yaw)) < math.radians(half_fov_deg)

    def pose_at(self, stamp):
        try:
            tr = self.tf.lookup_transform(self.P["odom_frame"], self.P["base_frame"], Time.from_msg(stamp))
        except Exception:
            return None
        q, p = tr.transform.rotation, tr.transform.translation
        return np.array([p.x, p.y]), math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))

    # ---- 50 Hz
    def tick(self):
        t = self.now()
        try:
            tr = self.tf.lookup_transform(self.P["odom_frame"], self.P["base_frame"], Time())
        except Exception:
            return
        if self.t0 is None:
            self.t0 = t
        if t - self.t0 < self.P["start_after"]:
            self.send("walk", (0.0, 0.0, 0.0))
            return
        q, p = tr.transform.rotation, tr.transform.translation
        d = np.array([p.x, p.y])
        yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        beh = self.beh
        # A belief nobody has refreshed for stale_s is a ghost only if the camera could see it: closer than stale_r the
        # ball is under the head, unseen, and the belief is all we have.
        beh.ball_age = t - self.ball_t
        stale = beh.state in ("approach", "align") and t - self.ball_t > self.P["stale_s"] and \
            self.ball is not None and np.linalg.norm(self.ball - d) >= self.P["stale_r"]
        lost = self.ball is None or self.person is None or stale or \
            (t - self.ball_t > self.P["lost_s"] and self.expect_ball_visible(d, yaw))
        looking = beh.state == "wait" and self.P["look_after"] and beh.t_state < self.P["look_s"]
        if beh.state not in ("settle", "kick", "done", "gave_up") and lost and not looking:
            if self.search_side is None:      # turn toward where the ball was last seen (left if never seen)
                side = 1.0
                if self.ball is not None:
                    v = self.ball - d
                    side = 1.0 if wrap(math.atan2(v[1], v[0]) - yaw) >= 0 else -1.0
                self.search_side = side
            self.search_s += CTRL_DT
            self.search_t += CTRL_DT
            # A ball closer than ~0.45 m is under the camera's view, so turning never finds it: back up first, and
            # again every 9 s of searching.
            near_ball = self.ball is not None and np.linalg.norm(self.ball - d) < 1.0
            back = (near_ball or self.search_t > 9.0) and self.search_t % 9.0 < self.P["back_s"]
            slot, twist = "walk", ((-self.P["back_vx"], 0.0, 0.0) if back else
                                   (0.0, 0.0, beh.yaw_cmd(self.search_side * self.P["yaw_cap"], floor=0.4)))
        else:
            self.search_side, self.search_t = None, 0.0
            slot, twist = beh.step(d, yaw, self.ball.copy() if self.ball is not None else d + 9.0, self.ball_speed(t))
        self.send(slot, twist)
        self.n += 1
        if self.dbg and self.n % 5 == 0:
            self.dbg.write(json.dumps({"t": round(t, 2), "st": beh.state, "slot": slot, "cmd": [round(c, 2) for c in twist],
                                       "srch": self.search_side is not None, "age": round(t - self.ball_t, 2),
                                       "ball": None if self.ball is None else [round(float(v), 3) for v in self.ball],
                                       "duck": [round(float(d[0]), 3), round(float(d[1]), 3), round(yaw, 3)]}) + "\n")
            if self.n % 50 == 0:
                self.dbg.flush()
        if self.n % 5 == 0:
            self.pub_state.publish(String(data=json.dumps({
                "t": round(t, 2), "state": beh.state, "kicks": beh.kicks, "slot": slot,
                "cmd": [round(c, 3) for c in twist], "searching": self.search_side is not None,
                "ball": None if self.ball is None else [round(float(v), 3) for v in self.ball],
                "person": None if self.person is None else [round(float(v), 3) for v in self.person],
                "duck": [round(float(d[0]), 3), round(float(d[1]), 3), round(yaw, 3)],
                "search_s": round(self.search_s, 2),
                "stage_time": {k: round(v, 1) for k, v in beh.stage_time.items()}})))

    def send(self, slot, twist):
        if slot != self.slot:
            self.slot = slot
        self.pub_sel.publish(String(data=slot))
        m = Twist()
        m.linear.x, m.linear.y, m.angular.z = (float(v) for v in twist)
        self.pub_cmd.publish(m)


def main():
    rclpy.init(args=sys.argv)
    n = BallGame()
    try:
        rclpy.spin(n)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        n.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
