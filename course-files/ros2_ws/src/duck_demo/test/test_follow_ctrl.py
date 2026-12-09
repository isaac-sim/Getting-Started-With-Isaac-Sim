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

"""Offline tests for follow_ctrl.FollowCtrl (no Isaac Sim, no ROS, no numpy). Run from this folder:

    python3 -m pytest -q test_follow_ctrl.py        (host: `uv run --with pytest python -m pytest -q test_follow_ctrl.py`)

Covers the controller's rules: no forward motion under 0.45 m (track and raw estimates), the speed cap, search
after > 1 s lost, and the 0.7-0.9 m band, the last one closed-loop against a kinematic duck (unicycle with the walk
policy's limits) following a scripted walker on the sim's waypoint loop (0.22 m/s, 3 s pauses).
"""
import math

import pytest

from duck_demo.follow_ctrl import DEFAULTS, FollowCtrl, wrap

DT = 0.02


def track(x, y, vx=0.0, vy=0.0, t=0.0, age=0.0, valid=True, state="tracking"):
    return {"t": t, "valid": valid, "state": state, "age": age, "x": x, "y": y, "vx": vx, "vy": vy}


def run_static(ctrl, duck, tr, seconds, people=()):
    out, t = [], 0.0
    while t < seconds:
        tr = dict(tr, t=t)
        out.append((ctrl.step(t, duck, tr, people), dict(ctrl.info)))
        t += DT
    return out


# ---------------------------------------------------------------- too close
@pytest.mark.parametrize("r", [0.44, 0.40, 0.30, 0.20])
def test_stop_under_045_tracked(r):
    """Tracked person r m ahead and walking away fast: still no forward motion."""
    c = FollowCtrl()
    out = run_static(c, (0.0, 0.0, 0.0), track(r, 0.0, vx=0.5), 2.0)
    assert all(cmd[0] == 0.0 for cmd, _ in out)
    assert all(i["state"] == "too-close" for _, i in out)
    assert out[-1][1]["distance"] == pytest.approx(r, abs=1e-3)


def test_stop_from_full_speed_is_immediate():
    """Walking at the cap, then the person is suddenly 0.4 m ahead: vx 0 on the very next tick (no ramp-down)."""
    c = FollowCtrl()
    out = run_static(c, (0.0, 0.0, 0.0), track(2.0, 0.0, vx=0.3), 2.0)
    assert out[-1][0][0] == pytest.approx(DEFAULTS["max_vx"])
    cmd = c.step(2.02, (0.0, 0.0, 0.0), track(0.4, 0.0, t=2.02))
    assert cmd[0] == 0.0 and c.info["state"] == "too-close"


def test_hold_for_raw_estimate_of_another_person():
    """An untracked person estimate 0.3 m ahead blocks the duck; once it steps aside (0.3, 1.2) or is older than 0.5 s, the duck walks again."""
    c = FollowCtrl()
    tr = track(2.0, 0.0)
    t, blocked = 0.0, []
    while t < 2.0:
        blocked.append(c.step(t, (0.0, 0.0, 0.0), dict(tr, t=t), [(t, 0.30, 0.0)])[0])
        t += DT
    assert max(blocked) == 0.0 and c.info["state"] == "too-close"
    walk = []
    while t < 4.0:
        walk.append(c.step(t, (0.0, 0.0, 0.0), dict(tr, t=t), [(t, 0.30, 1.2), (t - 0.6, 0.3, 0.0)])[0])
        t += DT
    assert max(walk) > 0.2 and c.info["state"] == "following"


def test_person_behind_does_not_block():
    c = FollowCtrl()
    out = run_static(c, (0.0, 0.0, 0.0), track(2.0, 0.0), 2.0, people=[(1.0, -0.3, 0.0)])
    assert out[-1][0][0] > 0.2


def test_too_close_still_turns_to_face():
    c = FollowCtrl()
    for t in (0.0, 0.02):
        cmd = c.step(t, (0.0, 0.0, 0.0), track(0.3, 0.2, t=t))
    assert cmd[0] == 0.0 and cmd[2] > 0.0 and c.info["state"] == "too-close"


# ---------------------------------------------------------------- speed cap
@pytest.mark.parametrize("dist,v", [(1.5, 0.0), (3.0, 0.22), (5.0, 1.2), (0.9, 2.0)])
def test_speed_cap(dist, v):
    c = FollowCtrl()
    out = run_static(c, (0.0, 0.0, 0.0), track(dist, 0.0, vx=v), 5.0)
    vxs = [cmd[0] for cmd, _ in out]
    assert max(vxs) <= DEFAULTS["max_vx"] + 1e-9
    assert all(cmd[1] == 0.0 for cmd, _ in out)                   # never sideways
    assert all(abs(cmd[2]) <= DEFAULTS["yaw_cap"] + 1e-9 for cmd, _ in out)
    wzs = [cmd[2] for cmd, _ in out]
    assert max(abs(b - a) for a, b in zip(wzs, wzs[1:])) <= DEFAULTS["max_yaw_acc"] * DT + 1e-9
    acc = [(b - a) / DT for a, b in zip(vxs, vxs[1:])]
    assert max(acc) <= DEFAULTS["max_acc"] + 1e-6                  # ramped up
    assert min(acc) >= -DEFAULTS["max_dec"] - 1e-6


def test_speed_cap_param():
    c = FollowCtrl(max_vx=0.25)
    out = run_static(c, (0.0, 0.0, 0.0), track(3.0, 0.0, vx=0.3), 5.0)
    assert max(cmd[0] for cmd, _ in out) == pytest.approx(0.25)


def test_walk_yaw_cap_and_turn_first():
    """While walking |wz| <= walk_yaw_cap (MR stumbles at vx 0.2-0.3 with wz 0.8); a person off to the side beyond
    turn_first: stop (within max_dec) and turn in place at up to yaw_cap."""
    c = FollowCtrl()
    out = run_static(c, (0.0, 0.0, 0.0), track(2.0, 0.6), 3.0)        # bearing 0.29 rad: walk and steer
    assert out[-1][0][0] > 0.1 and abs(out[-1][0][2]) <= DEFAULTS["walk_yaw_cap"] + 1e-9
    out = run_static(c, (0.0, 0.0, 0.0), track(1.2, 1.2), 1.5)        # bearing 0.79 rad: turn first (brake 0.75 s at
                                                                       # max_dec, then wz ramps to yaw_cap)
    assert out[-1][0][0] == 0.0 and out[-1][0][2] == pytest.approx(DEFAULTS["yaw_cap"])
    assert all(abs(cmd[2]) <= DEFAULTS["walk_yaw_cap"] + 1e-9 for cmd, _ in out if cmd[0] > 0.0)


def test_never_backwards():
    c = FollowCtrl()
    out = run_static(c, (0.0, 0.0, 0.0), track(0.55, 0.0, vx=-0.3), 2.0)
    assert min(cmd[0] for cmd, _ in out) == 0.0


# ---------------------------------------------------------------- lost -> search
def test_search_after_lost_more_than_1s():
    """Track coasts (age grows): keep following on the prediction while age <= 1 s, then turn in place toward the
    side the person was last seen on."""
    c = FollowCtrl()
    duck = (0.0, 0.0, 0.0)
    t = 0.0
    while t < 2.0:                                   # seen 1.5 m ahead, slightly left
        c.step(t, duck, track(1.5, 0.3, t=t))
        t += DT
    last_hit = t
    states = []
    while t < last_hit + 2.0:
        age = t - last_hit
        tr = track(1.5, 0.3, t=t, age=age, valid=age <= 1.0, state="coasting" if age <= 1.0 else "lost")
        cmd = c.step(t, duck, tr)
        states.append((age, c.info["state"], cmd))
        t += DT
    before = [s for a, s, _ in states if a <= 0.98]
    after = [(s, cmd) for a, s, cmd in states if a > 1.02]
    assert "searching" not in before
    assert after and all(s == "searching" for s, _ in after)
    assert all(cmd[0] == 0.0 and cmd[2] > 0.0 for _, cmd in after)                      # turn left in place
    assert after[-1][1][2] == pytest.approx(DEFAULTS["search_wz"])                        # (ramped up to search_wz)


def test_search_turns_toward_last_side_and_stale_messages():
    c = FollowCtrl()
    c.step(0.0, (0.0, 0.0, 0.0), track(1.5, -0.5))   # last seen on the right
    # the last /person_track message itself stops arriving: valid but 1.2 s old -> searching
    for t in (1.2, 1.22):
        cmd = c.step(t, (0.0, 0.0, 0.0), track(1.5, -0.5, t=0.0))
    assert c.info["state"] == "searching" and cmd[0] == 0.0 and cmd[2] < 0.0


def test_search_when_never_seen_and_reacquire():
    c = FollowCtrl()
    for tr in (None, track(None, None, valid=False, state="none")):
        cmd = c.step(0.0, (0.0, 0.0, 0.0), tr)
        assert c.info["state"] == "searching" and cmd[0] == 0.0 and cmd[2] != 0.0
    out = run_static(c, (0.0, 0.0, 0.0), track(1.5, 0.0), 1.0)
    assert out[-1][1]["state"] == "following" and c.search_s == 0.0


def test_velstand_yaw_remap():
    c = FollowCtrl(yaw_remap=True)
    assert c.yaw_cmd(0.6) == pytest.approx(0.33 + 1.0)
    assert c.yaw_cmd(-0.05) == pytest.approx(-(0.33 + 0.25))
    assert c.yaw_cmd(0.0) == 0.0


# ---------------------------------------------------------------- band keeping (closed loop)
WAYPOINTS = [(1.8, 0.0), (1.4, -1.2), (-1.0, -0.7), (-1.0, 1.0), (0.6, 1.4)]   # sim_walker.DEFAULT_WAYPOINTS


def walker(speed=0.22, pause=3.0, start=2.0):
    """Generator of (x, y, vx, vy) per DT: waits `start` s at waypoint 0, then walks the loop with pauses."""
    i, (x, y) = 0, WAYPOINTS[0]
    for _ in range(int(start / DT)):
        yield x, y, 0.0, 0.0
    while True:
        tx, ty = WAYPOINTS[(i + 1) % len(WAYPOINTS)]
        while True:
            d = math.hypot(tx - x, ty - y)
            if d < speed * DT:
                x, y = tx, ty
                break
            vx, vy = speed * (tx - x) / d, speed * (ty - y) / d
            x, y = x + vx * DT, y + vy * DT
            yield x, y, vx, vy
        for _ in range(int(pause / DT)):
            yield x, y, 0.0, 0.0
        i += 1


def simulate(seconds=130.0, speed_ratio=0.93, wz_ratio=1.0, track_rate=20.0, latency=0.1, **params):
    """Kinematic duck (forward speed = ratio * command, first-order lag 0.3 s; the MR policy tracks 0.92-0.99) following
    the scripted walker; the track is the truth at track_rate Hz, `latency` s old. Duck starts 1.4 m behind wp 0."""
    c = FollowCtrl(**params)
    x, y, yaw = WAYPOINTS[0][0] - 1.4, 0.0, 0.0
    v = w = 0.0
    W = walker()
    hist, out = [], []
    t, next_track, tr = 0.0, 0.0, None
    while t < seconds:
        px, py, pvx, pvy = next(W)
        hist.append((t, px, py, pvx, pvy))
        if t >= next_track:
            lag = [h for h in hist if h[0] <= t - latency] or hist[:1]
            h = lag[-1]
            tr = track(h[1], h[2], h[3], h[4], t=t, age=t - h[0])
            next_track += 1.0 / track_rate
        cmd = c.step(t, (x, y, yaw), tr)
        a = DT / 0.3
        v += a * (speed_ratio * cmd[0] - v)
        w += a * (wz_ratio * cmd[2] - w)
        x, y, yaw = x + v * math.cos(yaw) * DT, y + v * math.sin(yaw) * DT, wrap(yaw + w * DT)
        out.append({"t": t, "d": math.hypot(px - x, py - y), "state": c.info["state"], "vx": cmd[0]})
        t += DT
    return out


def test_band_keeping_closed_loop():
    out = [o for o in simulate() if o["t"] >= 10.0]           # after the initial catch-up
    d = [o["d"] for o in out]
    in_band = sum(0.5 <= x <= 1.2 for x in d) / len(d)
    target_band = sum(0.7 - 0.05 <= x <= 0.9 + 0.05 for x in d) / len(d)
    assert in_band >= 0.95, in_band                            # pass mark band (gt: >= 85 %)
    assert target_band >= 0.75, target_band                    # the 0.7-0.9 m target band itself (0.80 before wz_tau:
                                                               # the smoothed turn lags the walker's corners a little)
    assert min(d) > DEFAULTS["stop_dist"]
    assert 0.7 <= sorted(d)[len(d) // 2] <= 0.95               # median near the 0.8 m target
    assert {o["state"] for o in out} <= {"following", "holding", "too-close"}
    assert max(o["vx"] for o in out) <= DEFAULTS["max_vx"] + 1e-9


def test_band_keeping_slow_duck():
    """velstand-like duck (reaches ~half the command): can't keep up at 0.22 m/s, but must stay safe (never closer
    than stop_dist) and catch up in the pauses."""
    out = [o for o in simulate(speed_ratio=0.5) if o["t"] >= 10.0]
    assert min(o["d"] for o in out) > DEFAULTS["stop_dist"]


def test_holds_when_person_stands_inside_band():
    c = FollowCtrl()
    out = run_static(c, (0.0, 0.0, 0.0), track(0.75, 0.0), 3.0)
    assert all(cmd[0] == 0.0 for cmd, _ in out) and out[-1][1]["state"] == "holding"
    out = run_static(c, (0.0, 0.0, 0.0), track(1.1, 0.0), 6.0)
    assert out[-1][1]["state"] == "following" and out[-1][0][0] > 0.0   # 1.1 m: close in toward 0.8


def test_feed_forward_capped():
    """A tracker velocity spike (range over-read) must not drive the duck faster toward the person than v_away_max."""
    c = FollowCtrl()
    track = {"valid": True, "state": "tracking", "age": 0.0, "t": 0.0, "x": 0.75, "y": 0.0, "vx": 0.8, "vy": 0.0}
    for i in range(200):
        t = i * 0.02
        c.step(t, (0.0, 0.0, 0.0), dict(track, t=t))
    assert c.info["v_away"] <= DEFAULTS["v_away_max"] + 1e-9
    assert c.vx <= DEFAULTS["v_away_max"] + 1e-6


# ---------------------------------------------------------------- detector over-reads near the person
def test_near_window_holds_on_two_short_reads():
    """Track over-reads (1.2 m, person paused); two raw estimates in the last second say 0.55-0.6 m: no forward motion."""
    c = FollowCtrl()
    people = [(-0.3, 0.6, 0.02), (-0.1, 0.55, -0.01), (0.0, 1.3, 0.0)]
    out = run_static(c, (0.0, 0.0, 0.0), track(1.2, 0.0), 0.5, people=people)
    assert all(cmd[0] == 0.0 for cmd, _ in out)
    assert out[-1][1]["distance"] == pytest.approx(1.2, abs=1e-3) and out[-1][1]["near"] == pytest.approx(0.6, abs=0.02)


def test_near_window_ignores_single_short_read():
    """One stray short read is not enough (2nd-smallest rule): the duck still walks to a 1.2 m person."""
    c = FollowCtrl()
    people = [(-0.2, 0.5, 0.0), (-0.1, 1.2, 0.0)]
    out = run_static(c, (0.0, 0.0, 0.0), track(1.2, 0.0), 1.0, people=[(tt + 0.0, x, y) for tt, x, y in people])
    assert out[-1][0][0] > 0.2


def test_near_window_ignores_other_bearing():
    """Short reads well off the track's bearing (another person / a false box) don't stop the follow."""
    c = FollowCtrl()
    people = [(-0.2, 0.3, 0.4), (-0.1, 0.3, 0.42)]
    out = run_static(c, (0.0, 0.0, 0.0), track(1.2, 0.0), 1.0, people=people)
    assert out[-1][0][0] > 0.2


# ---------------------------------------------------------------- wz low-pass while walking, start_vx
def test_wz_tau_smooths_gait_sway_while_walking():
    """Bearing sways +-0.04 rad at 2.3 Hz (the duck's gait): with wz_tau the walking turn command's swing is much
    smaller than without (k_yaw * 0.04 = 0.06 rad/s)."""
    def swing(tau):
        c = FollowCtrl(wz_tau=tau)
        wz = []
        t = 0.0
        while t < 6.0:
            yaw = 0.04 * math.sin(2 * math.pi * 2.3 * t)
            cmd = c.step(t, (0.0, 0.0, yaw), track(2.0, 0.0, t=t))
            if t > 3.0:
                assert cmd[0] > 0.0                                  # walking toward a 2 m person
                wz.append(cmd[2])
            t += DT
        return max(wz) - min(wz)
    assert swing(0.4) < 0.3 * swing(0.0)


def test_wz_tau_off_when_standing_and_searching():
    """Turning in place (turn first) and searching are not filtered: wz reaches yaw_cap / search_wz as before."""
    c = FollowCtrl()
    out = run_static(c, (0.0, 0.0, 0.0), track(1.2, 1.2), 1.0)      # standing turn from rest
    assert all(cmd[0] == 0.0 for cmd, _ in out) and out[-1][0][2] == pytest.approx(DEFAULTS["yaw_cap"])
    assert c.wz_f is None
    out = run_static(c, (0.0, 0.0, 0.0), track(1.2, 0.0, valid=False), 1.0)
    assert out[-1][1]["state"] == "searching" and abs(out[-1][0][2]) == pytest.approx(DEFAULTS["search_wz"])
    assert c.wz_f is None


def test_start_vx_jumps_to_walk_speed():
    """start_vx > 0: the first walking tick commands start_vx (no ramp through 0.05-0.2 m/s); 0 = the old ramp."""
    c = FollowCtrl(start_vx=0.25)
    out = run_static(c, (0.0, 0.0, 0.0), track(1.5, 0.0), 0.5)
    first = next(cmd[0] for cmd, _ in out if cmd[0] > 0.0)
    assert first == pytest.approx(0.25)
    c = FollowCtrl()
    out = run_static(c, (0.0, 0.0, 0.0), track(1.5, 0.0), 0.5)
    assert next(cmd[0] for cmd, _ in out if cmd[0] > 0.0) < 0.05


def test_bound_window_caps_over_read_range():
    """Track over-reads 1.3 m; raw reads 1.2-1.5 s ago put the (paused) person at 0.4-0.45 m: the reachability bound
    (read + bound_vmax * age < 0.9 m) keeps the duck standing. Off (bound_window 0) it walks."""
    people = [(-1.5, 0.4, 0.0), (-1.2, 0.45, 0.0), (-0.05, 1.3, 0.0)]
    c = FollowCtrl(bound_window=3.0)
    out = run_static(c, (0.0, 0.0, 0.0), track(1.3, 0.0), 0.4, people=people)
    assert all(cmd[0] == 0.0 for cmd, _ in out)
    assert out[0][1]["near"] == pytest.approx(0.4 + 0.22 * 1.5, abs=0.01)     # 2nd-smallest bound
    c = FollowCtrl(bound_window=0.0, near_window=0.0)
    out = run_static(c, (0.0, 0.0, 0.0), track(1.3, 0.0), 1.0, people=people)
    assert out[-1][0][0] > 0.0


def test_bound_window_lets_a_leaving_person_go():
    """Old reads near, but the bound grows with age (bound_vmax): 2.5 s old 0.6 m reads allow 1.15 m, and once they
    are older than bound_window they don't count at all."""
    people = [(-2.5, 0.6, 0.0), (-2.4, 0.6, 0.0)]
    c = FollowCtrl(bound_window=3.0)
    out = run_static(c, (0.0, 0.0, 0.0), track(1.3, 0.0), 0.02, people=people)
    assert out[-1][1]["near"] == pytest.approx(0.6 + 0.22 * 2.5, abs=0.01)
    out = run_static(c, (0.0, 0.0, 0.0), track(1.3, 0.0), 0.7, people=people)
    assert out[-1][1]["near"] == pytest.approx(1.3)


def test_keep_dist_keeps_walking_behind_a_leaving_person():
    """Walking at 0.66 m (inside band_lo) behind a person walking away at 0.2 m/s: keep_dist 0.6 keeps the duck walking
    (no stop/restart); off, it stops. A person who is not leaving still stops it."""
    def walk_then(c, vx_person):
        out, t = [], 0.0
        while t < 2.5:                                       # walk 1.5 s (far, leaving), then the person is at 0.66 m
            tr = track(1.0, 0.0, vx=0.2, t=t) if t < 1.5 else track(0.66, 0.0, vx=vx_person, t=t)
            out.append((c.step(t, (0.0, 0.0, 0.0), tr, ()), dict(c.info)))
            t += DT
        return out
    off = dict(sparse_hits=0)                                # (no raw reads here; sparse_hits is tested on its own)
    out = walk_then(FollowCtrl(keep_dist=0.6, **off), 0.2)
    assert all(cmd[0] >= 0.25 - 1e-9 for cmd, _ in out[-3:])
    out = walk_then(FollowCtrl(**off), 0.2)
    assert out[-1][0][0] < 0.25
    out = walk_then(FollowCtrl(keep_dist=0.6, **off), 0.0)
    assert out[-1][0][0] < 0.25


def test_vx_tau_smooths_range_noise_while_walking():
    """Range estimate jumping 0.9 <-> 1.05 m each tick (detector noise): vx_tau 0.5 cuts the tick-to-tick forward command
    change several-fold; a too-close stop still cuts vx to 0 at once."""
    def run(**kw):
        c, out, t = FollowCtrl(**kw), [], 0.0
        for i in range(60):
            r = 1.0 if i < 30 else (0.9 if i % 2 else 1.05)
            out.append(c.step(t, (0.0, 0.0, 0.0), track(r, 0.0, vx=0.12, t=t), ()))
            t += DT
        return c, out
    steps = lambda out: sum(abs(b[0] - a[0]) for a, b in zip(out[30:], out[31:]))
    _, raw = run()
    c, smooth = run(vx_tau=0.5)
    assert steps(smooth) < 0.3 * steps(raw)
    assert smooth[-1][0] >= 0.25
    t = 60 * DT
    assert c.step(t, (0.0, 0.0, 0.0), track(0.3, 0.0, t=t), ())[0] == 0.0


def test_ff_tau_keeps_walking_through_a_short_stop():
    """A bursty walker (1.0 m/s, then stopped) at 0.85 m: with ff_tau 2.0 the feed-forward remembers the pace and the
    duck keeps walking the first ticks of a stop; off, v_away drops to 0 at once."""
    def run(**kw):
        c, out, t = FollowCtrl(**kw), [], 0.0
        while t < 2.0:
            tr = track(1.0, 0.0, vx=0.3, t=t) if t < 1.5 else track(0.85, 0.0, vx=0.0, t=t)
            out.append(c.info.get("v_away") if c.step(t, (0.0, 0.0, 0.0), tr, ()) is not None else None)
            t += DT
        return c, out
    c, va = run(ff_tau=2.0)
    assert va[-1] > 0.15
    c, va = run()
    assert va[-1] == pytest.approx(0.0, abs=1e-6)


def test_sparse_hits_stops_walking_on_few_close_reads():
    """Track at 0.82 m, person walking away (the duck would walk): with only 4 raw reads in the last second (detector
    dropping frames up close) sparse_hits 6 keeps it standing; 10 reads/s, or the option off, it walks."""
    def run(n_reads, **kw):
        c, out, t = FollowCtrl(near_window=0.0, **kw), [], 0.0
        while t < 1.0:
            people = [(t - k / n_reads, 0.82, 0.0) for k in range(n_reads)]
            out.append(c.step(t, (0.0, 0.0, 0.0), track(0.82, 0.0, vx=0.2, t=t), people)[0])
            t += DT
        return out
    assert max(run(4, sparse_hits=6)) == 0.0
    assert max(run(10, sparse_hits=6)) > 0.0
    assert max(run(4, sparse_hits=0)) > 0.0


def test_search_raw_s_searches_toward_the_newest_raw_read():
    """Track last seen slightly left, then lost; the newest raw read (0.5 s old) is on the right: search_raw_s 1 turns
    right, the default keeps the track's side (left)."""
    def first_search_wz(**kw):
        c = FollowCtrl(**kw)
        t = 0.0
        while t < 0.5:
            c.step(t, (0.0, 0.0, 0.0), track(0.8, 0.2, t=t), [])
            t += DT
        people, t0 = [(t - 0.5, 0.6, -0.5)], t
        while t < t0 + 0.5:                                  # (wz is rate-limited from 0)
            wz = c.step(t, (0.0, 0.0, 0.0), None, people)[2]
            t += DT
        return wz
    assert first_search_wz() > 0
    assert first_search_wz(search_raw_s=1.0) < 0


def test_ff_gap_drops_feed_forward_when_track_reads_far_of_raw_reads():
    """Track says 1.3 m and leaving at 0.3 m/s, but raw reads keep saying 0.82 m (close-range over-read of the track):
    with ff_gap 0.25 the duck doesn't walk on the feed-forward; default (off) it does."""
    def max_vx(**kw):
        c = FollowCtrl(near_window=1.0, **kw)
        t, best = 0.0, 0.0
        while t < 3.0:
            people = [(t - k * 0.1, 0.82, 0.0) for k in range(10)]
            best = max(best, c.step(t, (0.0, 0.0, 0.0), track(1.3, 0.0, vx=0.3, t=t), people)[0])
            t += DT
        return best
    assert max_vx(ff_gap=0.0) > 0.1
    assert max_vx(ff_gap=0.25) == 0.0
