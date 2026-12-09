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

"""follow_ctrl: the follow-the-human controller, pure Python (no ROS, no numpy). Used by follow_person.py, tested
offline by test_follow_ctrl.py.

One call per control tick:  FollowCtrl.step(t, duck=(x, y, yaw), track=dict|None, people=[(t, x, y), ...])
returns (vx, vy, wz) for the walk policy and fills `self.info` (state, distance, ...). All positions are in odom.

  track   the latest /person_track message (person_tracker.py JSON: valid, state, x, y, vx, vy, t, ...), or None
  people  recent raw /person_estimate points in odom, (stamp, x, y): the too-close rule and the range checks use them

States (published on /follow/state):
  searching  no valid track (never seen, or lost for > lost_s = the tracker's 1.0 s): turn in place toward the side
             the person was last seen on
  too-close  a person (track or any raw estimate < people_max_age old) is within stop_dist (0.45 m) and in front:
             no forward motion (turning to face is still allowed)
  holding    tracked, forward command 0 (in or inside the band, person not walking away): stand and face them
  following  tracked, walking: vx = person's speed away from the duck (feed-forward) + k_dist * (range - target),
             capped at max_vx, rate-limited by max_acc, scaled down / zeroed when the person is off to the side

Range and bearing are recomputed every tick from the track's odom position (extrapolated with its velocity to now)
and the duck's current pose, so the duck's own turning doesn't lag the 20 Hz track.
"""
import math

DEFAULTS = {
    "target_dist": 0.8,     # m, middle of the 0.7-0.9 m band
    "band_lo": 0.7,         # m
    "band_hi": 0.9,         # m
    "stop_dist": 0.45,      # m, closer than this and in front: too-close, no forward motion
    "near_window": 1.0,     # s, the range for speed and stop decisions is min(track range, 2nd-smallest raw person
                            # range in this window): the detector over-reads 0.5 m as 0.9-1.4 m on some frames (the box
                            # is narrower than the body when it fills the frame) and rarely under-reads; 0 = off
    "bound_window": 3.0,    # s, range bound from older raw person estimates (0 = off): the person can't be further than
                            # |duck - old point| + bound_vmax * age, take the 2nd-smallest over this window. Up close the
                            # detector over-reads on many frames (box cut by the frame, dropouts while the track
                            # coasts), and the reads from 1-3 s before, further out, were right
    "ff_gap": 0.25,         # m, > 0: drop the speed-away feed-forward when the track's range exceeds the conservative
                            # (raw-based) range by more than this: the track's velocity then comes from close-range
                            # over-reads, not from the person leaving
    "bound_vmax": 0.22,     # m/s, fastest the person moves (a slow walker; for ours use 0.6, see follow_params)
    "sparse_hits": 6,       # raw person estimates in the last 1 s at or below this, with the range under sparse_near: don't
                            # walk (0 = off). The detector drops frames up close, and the surviving reads over-read
    "sparse_near": 0.85,    # m
    "people_max_age": 0.5,  # s, raw person estimates older than this are ignored by the too-close rule
    "max_vx": 0.3,          # m/s command cap: the walk policy's reliable range (a 0.3 command gives about 0.28 m/s)
    "min_vx": 0.05,         # m/s, smaller forward commands are sent as 0 (no creeping)
    "walk_min_vx": 0.25,    # m/s, walk at least this fast or stand: at a fixed 0.15-0.2 m/s the walk policy makes
                            # sudden yaw kicks, at 0.25-0.3 it doesn't (0 = off)
    "walk_start": 0.12,     # m/s, start walking when the desired speed reaches this (hysteresis with walk_stop)
    "walk_stop": 0.06,      # m/s, stop walking when the desired speed drops below this
    "walk_start_dist": 0.9, # m, start walking only from band_hi out, or when the person moves away >= walk_start_vaway
    "walk_start_vaway": 0.1,# m/s (a start at 0.85 m into a pausing person is a short walk burst, and bursts are what tip the duck)
    "walk_min_s": 1.0,      # s, once started keep walking at least this long unless closer than walk_hard_dist
    "walk_hard_dist": 0.6,  # m
    "walk_min_dist": 0.7,   # m, stop walking closer than this (band_lo); restart only from target_dist out
    "keep_dist": 0.0,       # m, while the person walks away (v_away >= walk_start_vaway) keep walking down to this range
                            # instead of walk_min_dist (0 = off)
    "start_vx": 0.0,        # m/s, a walk starts at this speed at once instead of ramping up from 0 (0 = off). The ramp
                            # passes 0.05-0.2 m/s, where the walk policy makes yaw kicks
    "max_acc": 0.4,         # m/s^2, forward command rate limit, speeding up
    "max_dec": 0.4,         # m/s^2, slowing down (braking hard while turning can tip the duck; too-close is an instant stop)
    "k_dist": 0.8,          # 1/s, range error -> forward speed
    "ff_gain": 1.0,         # x person's speed away from the duck (feed-forward)
    "ff_tau": 0.0,          # s, low-pass on the person's speed away (feed-forward and the hold/start rules; 0 = off).
                            # A walker moves in bursts: following the instantaneous speed stops the duck at every stop,
                            # and the mean pace keeps it walking through short stops
    "v_away_max": 0.3,      # m/s, feed-forward cap: a range over-read at a waypoint turn can make the tracker report
                            # 0.4-0.8 m/s and drive the duck into the person
    "k_yaw": 1.5,           # 1/s, bearing -> wz
    "yaw_cap": 0.8,         # rad/s, |wz| cap while turning in place
    "walk_yaw_cap": 0.4,    # rad/s, |wz| cap while walking: vx 0.2-0.3 with wz 0.8 makes the walk policy yaw the wrong
                            # way and stumble
    "turn_first": 0.45,     # rad, |bearing| above this: stop and turn in place (inside the head camera's +-0.54 rad
                            # half-FOV, so the person is still in frame when the turn starts)
    "max_yaw_acc": 2.0,     # rad/s^2, wz command rate limit (no step from 0 to 0.8 rad/s mid-stride)
    "wz_tau": 0.4,          # s, first-order low-pass on the turn command while walking (0 = off). The duck's gait sways its
                            # yaw at about 2.3 Hz and the bearing echoes that sway into wz; the walk policy answers a
                            # jittery wz with yaw kicks that can tip it over. 0.4 s cuts 2.3 Hz about 6x
    "vx_tau": 0.0,          # s, first-order low-pass on the forward demand while walking (0 = off). Detector range noise
                            # changes vx on most walking ticks, and a varying vx falls more often than a steady one.
                            # Stops (too-close, walk_min_dist) are not filtered
    "search_wz": 0.5,       # rad/s, turn-in-place rate while searching
    "search_raw_s": 0.0,    # s, > 0: on losing the track, search toward the newest raw person estimate if it is at
                            # most this old (else the track's last side)
    "lost_s": 1.0,          # s, track age above this = lost -> search (also the tracker's valid=false)
    "max_extrap": 1.0,      # s, never extrapolate the track further than this
    "yaw_remap": False,     # True for velstand (Pollen's runtime remap, as ball_game); False for the MR policy
    "yaw_floor": 0.15,      # rad/s, velstand only: smallest non-zero turn command before the remap
}

STATES = ("following", "holding", "too-close", "searching")


def wrap(a):
    return math.atan2(math.sin(a), math.cos(a))


def clip(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def to_base(duck, x, y):
    """Odom point -> duck base frame (x forward, y left)."""
    dx, dy = x - duck[0], y - duck[1]
    c, s = math.cos(duck[2]), math.sin(duck[2])
    return c * dx + s * dy, -s * dx + c * dy


def person_ahead_within(duck, people, t, r, max_age):
    """True if any person point (stamp, x, y) younger than max_age is in front of the duck (base x > 0) and closer than r."""
    for tt, x, y in people:
        if t - tt > max_age:
            continue
        bx, by = to_base(duck, x, y)
        if bx > 0 and math.hypot(bx, by) < r:
            return True
    return False


class FollowCtrl:
    def __init__(self, **params):
        unknown = set(params) - set(DEFAULTS)
        if unknown:
            raise ValueError(f"unknown FollowCtrl params: {sorted(unknown)}")
        self.p = {**DEFAULTS, **params}
        self.vx = 0.0                 # last forward command (for the rate limit)
        self.walking = False          # walk-floor hysteresis state
        self.walk_t0 = -1e9           # when the current walk started (walk_min_s)
        self.wz = 0.0                 # last turn command before the velstand remap (for the rate limit)
        self.vx_f = None              # low-passed forward demand (vx_tau)
        self.v_away_f = None          # low-passed person speed away (ff_tau)
        self.wz_f = None              # low-passed bearing-tracking turn demand (wz_tau); None = restart from raw
        self.t_last = None
        self.last_side = 1.0          # +1 = person last seen on the left (turn left to search)
        self.search_s = 0.0
        self.too_close_s = 0.0
        self.info = {}

    def yaw_cmd(self, c):
        """The MR policy takes wz as is. velstand needs Pollen's remap sign(c) * (0.33 + |c|/0.6) (ball_game.yaw_cmd)."""
        p = self.p
        if abs(c) < 0.02:
            return 0.0
        if not p["yaw_remap"]:
            return c
        if abs(c) < p["yaw_floor"]:
            c = math.copysign(p["yaw_floor"], c)
        return math.copysign(0.33 + abs(c) / 0.6, c)

    def _ramp(self, target, dt):
        self.vx = clip(target, self.vx - self.p["max_dec"] * dt, self.vx + self.p["max_acc"] * dt)
        if self.vx < self.p["min_vx"] and target < self.p["min_vx"]:
            self.vx = 0.0
        return self.vx

    def step(self, t, duck, track=None, people=()):
        """-> (vx, 0, wz) for /cmd_vel; fills self.info."""
        dt = 0.02 if self.t_last is None else clip(t - self.t_last, 0.0, 0.2)
        self.t_last = t
        vx, wz = self._decide(t, dt, duck, track, people)
        dw = self.p["max_yaw_acc"] * dt
        self.wz = clip(wz, self.wz - dw, self.wz + dw)
        return vx, 0.0, self.yaw_cmd(self.wz)

    def _decide(self, t, dt, duck, track, people):
        """-> (vx, wz before the rate limit and the velstand remap)."""
        p = self.p
        valid = bool(track) and track.get("valid") and track.get("x") is not None
        age = None
        if valid:
            age = track.get("age") or 0.0
            age += max(0.0, t - track.get("t", t))           # the message's own age on top
            valid = age <= p["lost_s"]
        info = {"t": round(t, 3), "track": (track or {}).get("state", "none"), "age": None if age is None else round(age, 3),
                "distance": None, "bearing": None}

        if not valid:                                        # ---- searching: turn in place
            if self.search_s == 0.0 and p["search_raw_s"] > 0 and people:
                tt, qx, qy = max(people, key=lambda q: q[0])
                if 0.0 <= t - tt <= p["search_raw_s"]:
                    qb = to_base(duck, qx, qy)
                    if abs(qb[1]) > 1e-3:
                        self.last_side = 1.0 if qb[1] > 0 else -1.0
            self.search_s += dt
            self.vx = 0.0                                     # turn in place only, never walk blind
            self.walking = False
            self.wz_f = None
            info.update(state="searching", search_s=round(self.search_s, 2))
            self.info = info
            return 0.0, self.last_side * p["search_wz"]

        # ---- tracked: range / bearing now, from the track extrapolated to t
        h = min(max(0.0, t - track.get("t", t)), p["max_extrap"])
        px, py = track["x"] + track.get("vx", 0.0) * h, track["y"] + track.get("vy", 0.0) * h
        bx, by = to_base(duck, px, py)
        rng, brg = math.hypot(bx, by), math.atan2(by, bx)
        if abs(brg) > 0.05:
            self.last_side = 1.0 if brg > 0 else -1.0
        # person's speed away from the duck (along the duck->person line), feed-forward only when moving away
        ux, uy = (px - duck[0]) / max(rng, 1e-6), (py - duck[1]) / max(rng, 1e-6)
        v_away = min(track.get("vx", 0.0) * ux + track.get("vy", 0.0) * uy, p["v_away_max"])
        if p["ff_tau"] > 0:
            self.v_away_f = v_away if self.v_away_f is None else \
                self.v_away_f + dt / (p["ff_tau"] + dt) * (v_away - self.v_away_f)
            v_away = self.v_away_f
        rng_track = rng
        if p["near_window"] > 0:                               # conservative range: raw estimates rarely read short
            tvx, tvy = track.get("vx", 0.0), track.get("vy", 0.0)   # move old points on with the track's velocity
            pts = [to_base(duck, x + tvx * (t - tt), y + tvy * (t - tt)) for tt, x, y in people
                   if 0.0 <= t - tt <= p["near_window"]]
            near = sorted(math.hypot(qx, qy) for qx, qy in pts
                          if qx > 0 and abs(math.atan2(qy, qx) - brg) < 0.6)   # same person: near the track's bearing
            if len(near) >= 2:
                rng = min(rng, near[1])
        if p["bound_window"] > 0:                              # reachability bound from older raw estimates
            bnd = sorted(math.hypot(x - duck[0], y - duck[1]) + p["bound_vmax"] * (t - tt) for tt, x, y in people
                         if 0.0 <= t - tt <= p["bound_window"] and
                         abs(wrap(math.atan2(y - duck[1], x - duck[0]) - duck[2] - brg)) < 0.6)
            if len(bnd) >= 2:
                rng = min(rng, bnd[1])
        if p["ff_gap"] > 0 and rng_track - rng > p["ff_gap"]:
            v_away = min(v_away, 0.0)
        vx_des = p["ff_gain"] * max(0.0, v_away) + p["k_dist"] * (rng - p["target_dist"])
        if rng < p["band_lo"]:                               # inside the band: never close in further
            vx_des = min(vx_des, p["ff_gain"] * max(0.0, v_away))
        if rng <= p["target_dist"] and v_away <= 0.05:       # at/inside target and the person isn't leaving: hold
            vx_des = 0.0
        vx_des = clip(vx_des, 0.0, p["max_vx"])
        if abs(brg) > p["turn_first"]:                        # person off to the side: turn first
            vx_des = 0.0
        else:
            vx_des *= max(0.0, math.cos(brg))
        sparse = p["sparse_hits"] > 0 and rng < p["sparse_near"] and \
            sum(1 for tt, _, _ in people if 0.0 <= t - tt <= 1.0) <= p["sparse_hits"]
        if sparse:                                            # few raw reads near the person: don't walk on a guess
            vx_des = 0.0
            self.walking = False
        if p["walk_min_vx"] > 0:                              # walk at >= walk_min_vx or stand, never in between
            if self.walking:
                committed = t - self.walk_t0 < p["walk_min_s"] and rng >= p["walk_hard_dist"] \
                    and abs(brg) <= p["turn_first"]
                min_dist = p["walk_min_dist"]
                if p["keep_dist"] > 0 and v_away >= p["walk_start_vaway"] and abs(brg) <= p["turn_first"]:
                    min_dist = min(min_dist, p["keep_dist"])
                    vx_des = max(vx_des, p["ff_gain"] * v_away)       # (inside band_lo vx_des is the feed-forward)
                self.walking = committed or (vx_des >= p["walk_stop"] and rng >= min_dist)
            else:
                self.walking = vx_des >= p["walk_start"] and \
                    (rng >= p["walk_start_dist"] or (rng >= p["target_dist"] and v_away >= p["walk_start_vaway"]))
                if self.walking:
                    self.walk_t0 = t
            vx_des = max(vx_des, p["walk_min_vx"]) if self.walking else 0.0
        if p["vx_tau"] > 0 and vx_des > 0.0:                 # smooth the walking speed demand (range noise)
            self.vx_f = vx_des if self.vx_f is None else self.vx_f + dt / (p["vx_tau"] + dt) * (vx_des - self.vx_f)
            vx_des = self.vx_f
        else:
            self.vx_f = None
        wz = clip(p["k_yaw"] * brg, -p["yaw_cap"], p["yaw_cap"])

        # ---- too close: the tracked person or any raw person estimate < stop_dist ahead
        close = (bx > 0 and rng < p["stop_dist"]) or \
            person_ahead_within(duck, people, t, p["stop_dist"], p["people_max_age"])
        if close:
            self.vx = 0.0                                     # hard stop, no ramp-down
            self.walking = False
            vx = 0.0
            self.too_close_s += dt
            state = "too-close"
        else:
            vx = self._ramp(vx_des, dt)
            if self.walking and p["start_vx"] > 0 and vx < p["start_vx"]:
                self.vx = vx = min(p["start_vx"], max(vx_des, p["walk_min_vx"]))
            state = "following" if vx > 0.0 else "holding"
            if vx > 0.0:
                wz = clip(wz, -p["walk_yaw_cap"], p["walk_yaw_cap"])
                if p["wz_tau"] > 0:                           # low-pass the turn while walking (gait sway in the bearing)
                    self.wz_f = wz if self.wz_f is None else self.wz_f + dt / (p["wz_tau"] + dt) * (wz - self.wz_f)
                    wz = self.wz_f
        if state != "following":                              # standing / turning in place: unfiltered, restart from raw
            self.wz_f = None
        self.search_s = 0.0
        info.update(sparse=sparse) if p["sparse_hits"] > 0 else None
        info.update(state=state, distance=round(rng_track, 3), near=round(rng, 3), bearing=round(brg, 3), v_away=round(v_away, 3),
                    too_close_s=round(self.too_close_s, 2))
        self.info = info
        return vx, wz
