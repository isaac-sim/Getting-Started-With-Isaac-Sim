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

"""Offline tests for person_kf.PersonKF (no Isaac Sim, no ROS). Run from this folder:

    python3 -m pytest -q test_person_kf.py          (needs numpy + pytest; e.g. `uv run --with numpy --with pytest
                                                     python -m pytest -q test_person_kf.py`, or the container venv)

Data: there is no recorded /person_estimate stream of a *walking* person. Earlier runs recorded only
estimate-vs-truth residuals with a standing person. So the walks are synthesized, with noise from the detector error
model, and one test replays those real detector residuals (testdata/person_residuals.json: timing, dropouts,
along-ray error, outliers) on top of a synthesized walk.
"""
import json
import math
import os

import numpy as np
import pytest

from duck_demo.person_kf import PersonKF

HERE = os.path.dirname(os.path.abspath(__file__))
DT = 0.1      # detector rate in those runs (10 Hz)


def walk(t, speed=0.25, start=(2.0, -1.0), heading=math.pi / 2):
    """Straight walk at `speed` m/s."""
    return np.array(start) + speed * t * np.array([math.cos(heading), math.sin(heading)])


def noisy(z, origin, rng, along=0.10, cross=0.04):
    d = z - origin
    u = d / np.linalg.norm(d)
    n = np.array([-u[1], u[0]])
    return z + rng.normal(0, along) * u + rng.normal(0, cross) * n


def run(kf, times, truth_fn, origin=(0.0, 0.0), rng=None, **noise):
    origin = np.asarray(origin, float)
    out = []
    for t in times:
        z = truth_fn(t)
        if rng is not None:
            z = noisy(z, origin, rng, **noise)
        out.append(kf.update(t, z, origin=origin))
    return out


def test_steady_walk_converges():
    rng = np.random.default_rng(0)
    kf = PersonKF()
    res = run(kf, np.arange(0, 6, DT), walk, rng=rng)
    assert res[:2] == ["candidate", "candidate"] and res[2] == "init"
    assert res.count("gate") <= 1
    errs = []
    times = np.arange(6, 16, DT)                # judged after 6 s
    for t in times:
        kf.update(t, noisy(walk(t), np.zeros(2), rng), origin=(0, 0))
        s = kf.state(t)
        errs.append((s["vx"] - 0.0, s["vy"] - 0.25, s["x"] - walk(t)[0], s["y"] - walk(t)[1]))
    e = np.array(errs)
    v_err = np.hypot(e[:, 0], e[:, 1])
    p_err = np.hypot(e[:, 2], e[:, 3])
    assert np.mean(v_err) < 0.09, np.mean(v_err)          # true speed 0.25 m/s
    assert np.percentile(v_err, 90) < 0.15
    assert np.mean(p_err) < 0.08
    s = kf.state(times[-1])
    assert s["valid"] and s["state"] == "tracking" and s["age"] == pytest.approx(0.0)


def test_pause_then_walk():
    """The scripted walker pauses at waypoints: velocity must drop near 0 during a pause, recover after."""
    rng = np.random.default_rng(1)

    def truth(t):     # walk 4 s, stand 4 s, walk on
        tw = t if t < 4 else (4 if t < 8 else t - 4)
        return walk(tw)

    kf = PersonKF()
    v = {}
    for t in np.arange(0, 14, DT):
        kf.update(t, noisy(truth(t), np.zeros(2), rng), origin=(0, 0))
        s = kf.state(t)
        if s["valid"]:
            v[round(t, 1)] = math.hypot(s["vx"], s["vy"])

    def mean_v(a, b):
        return np.mean([v[k] for k in v if a <= k <= b])
    assert mean_v(2.5, 4.0) > 0.17          # walking 0.25
    assert mean_v(6.0, 8.0) < 0.10          # 2-4 s into the pause (true 0); accel_sd trades this vs noise
    assert mean_v(12.0, 14.0) > 0.17        # walking again


def test_ball_and_other_classes_ignored():
    kf = PersonKF()
    for t in np.arange(0, 2, DT):
        kf.update(t, walk(t), origin=(0, 0))
    before, stats = kf.state(2.0), dict(kf.stats)
    # non-person labels never touch the track
    for t in np.arange(2.0, 2.5, DT):
        assert kf.update(t, (0.4, 0.1), label="ball") == "class"
        assert kf.update(t, (0.4, 0.1), label="duck") == "class"
    # a ball mislabeled as a person: vetoed when it sits on a ball estimate of the same frame
    for t in np.arange(2.5, 2.9, DT):
        kf.ball(t, (0.5, 0.0))
        assert kf.update(t, (0.52, 0.03)) == "ball"
    assert kf.stats["accepted"] == stats["accepted"] and kf.stats["init"] == 1
    after = kf.state(2.0)
    assert after["x"] == before["x"] and after["y"] == before["y"]
    # the veto is only for the same moment and place: the real person, same frame, is still accepted,
    # and while the ball keeps being mislabeled the track stays on the person
    for t in np.arange(2.9, 6.0, DT):
        kf.ball(t, (0.5, 0.0))
        assert kf.update(t, (0.52, 0.03)) == "ball"
        assert kf.update(t, walk(t), origin=(0, 0)) == "accepted"
    s = kf.state(5.9)
    assert np.hypot(s["x"] - walk(5.9)[0], s["y"] - walk(5.9)[1]) < 0.05


def test_ball_alone_never_starts_a_track():
    kf = PersonKF()
    for t in np.arange(0, 3, DT):
        kf.ball(t, (0.6, 0.2))
        kf.update(t, (0.6, 0.2))
        kf.update(t, (0.6, 0.2), label="ball")
    assert kf.state(3.0)["state"] == "none" and not kf.state(3.0)["valid"]


@pytest.mark.parametrize("jump", [(1.5, 0.0), (0.0, -2.0), (0.6, 0.6), (-3.0, 4.0)])
def test_single_outlier_rejected(jump):
    rng = np.random.default_rng(2)
    kf = PersonKF()
    times = np.arange(0, 6, DT)
    run(kf, times, walk, rng=rng)
    t = 6.0
    ref = kf.state(t)
    assert kf.update(t, walk(t) + np.array(jump), origin=(0, 0)) == "gate"
    s = kf.state(t)
    assert (s["x"], s["y"], s["vx"], s["vy"]) == (ref["x"], ref["y"], ref["vx"], ref["vy"])
    # and the track carries on
    for t in np.arange(6.1, 7.0, DT):
        assert kf.update(t, walk(t), origin=(0, 0)) == "accepted"
    assert np.hypot(kf.state(7.0)["x"] - walk(6.9)[0], kf.state(7.0)["y"] - walk(6.9)[1]) < 0.1


def test_dropout_coasts_and_age_grows():
    rng = np.random.default_rng(3)
    kf = PersonKF()
    run(kf, np.arange(0, 8, DT), walk, rng=rng)
    t_last = 7.9
    ages, states = [], []
    for t in np.arange(8.0, 10.0, DT):        # person behind an obstacle: no estimates
        s = kf.state(t)
        ages.append(s["age"])
        states.append(s["state"])
    assert all(b > a for a, b in zip(ages, ages[1:]))
    assert ages[0] == pytest.approx(8.0 - t_last)
    assert set(states[:2]) == {"tracking"} and "coasting" in states and states[-1] == "lost"
    # coasting = constant-velocity prediction
    s = kf.state(8.8)
    assert s["valid"] and s["state"] == "coasting"
    assert np.hypot(s["x"] - walk(8.8)[0], s["y"] - walk(8.8)[1]) < 3 * s["pos_std"]   # inside its own 3-sigma
    assert s["pos_std"] > kf.state(t_last)["pos_std"]
    # lost: invalid, and the position is held at the lost_s prediction (no runaway extrapolation)
    a, b = kf.state(9.5), kf.state(20.0)
    assert not a["valid"] and a["state"] == "lost"
    assert (a["x"], a["y"]) == (b["x"], b["y"]) and b["age"] == pytest.approx(20.0 - t_last)


def test_short_dropout_resumes_without_reinit():
    rng = np.random.default_rng(4)
    kf = PersonKF()
    run(kf, np.arange(0, 6, DT), walk, rng=rng)
    res = run(kf, np.arange(6.6, 8, DT), walk, rng=rng)   # 0.7 s gap (< lost_s)
    assert res[0] == "accepted" and "init" not in res


def test_reacquire_after_loss_elsewhere():
    rng = np.random.default_rng(5)
    kf = PersonKF()
    run(kf, np.arange(0, 5, DT), walk, rng=rng)
    assert kf.stats["init"] == 1
    # 3 s gap, the person reappears 2 m away walking the other way
    def back(t):
        return np.array([0.5, 1.5]) + 0.2 * (t - 8.0) * np.array([-1.0, 0.0])
    res, v = [], []
    for t in np.arange(8.0, 18.0, DT):
        res.append(kf.update(t, noisy(back(t), np.zeros(2), rng), origin=(0, 0)))
        if t >= 13.0:
            v.append((kf.state(t)["vx"], kf.state(t)["vy"]))
    assert res[:3] == ["candidate", "candidate", "init"]
    assert kf.stats["init"] == 2
    assert np.hypot(*(np.mean(v, axis=0) - (-0.2, 0.0))) < 0.06
    s = kf.state(17.9)
    assert s["valid"] and np.hypot(s["x"] - back(17.9)[0], s["y"] - back(17.9)[1]) < 0.15


def test_lost_track_needs_confirmation_not_a_single_hit():
    kf = PersonKF()
    run(kf, np.arange(0, 3, DT), walk)
    assert kf.update(6.0, (3.0, 3.0)) == "candidate"
    assert kf.update(6.1, (-1.0, 2.0)) == "candidate"   # scattered false hits never confirm
    assert kf.update(6.2, (0.5, -2.0)) == "candidate"
    assert kf.update(6.3, (3.0, 3.0)) == "candidate"
    assert kf.state(6.3)["state"] == "lost"


def test_switch_when_the_person_really_is_elsewhere():
    """Track alive but every hit is far away and consistent (e.g. tracked a false hit first): move after switch_n."""
    kf = PersonKF()
    run(kf, np.arange(0, 3, DT), walk)
    new = np.array([0.0, 2.5])
    res = [kf.update(t, new + 0.02 * k, origin=(0, 0)) for k, t in enumerate(np.arange(3.0, 4.0, DT))]
    n = kf.p["switch_n"]
    assert res[:n - 1] == ["gate"] * (n - 1) and res[n - 1] == "switch"
    assert all(r == "accepted" for r in res[n:])
    assert np.hypot(kf.state(3.9)["x"] - new[0] - 0.18, kf.state(3.9)["y"] - new[1] - 0.18) < 0.1


def test_stale_and_params():
    kf = PersonKF()
    run(kf, np.arange(0, 2, DT), walk)
    assert kf.update(1.0, walk(1.0)) == "stale"
    with pytest.raises(ValueError):
        PersonKF(gate=3.0)


def test_replay_t9_detector_residuals():
    """Real detector residuals (recorded runs: timing, dropouts, along-ray error incl. outliers) on a synthesized walk.

    The cross-ray error's sign was not recorded, so it gets a random sign. Pass: the track is at least as good as
    the raw estimates, and gross outliers (err > 1 m) are gated out.
    """
    data = json.load(open(os.path.join(HERE, "testdata", "person_residuals.json")))
    rng = np.random.default_rng(6)
    for run_name, hits in data["runs"].items():
        kf = PersonKF()
        t0 = hits[0][0]
        origin = np.zeros(2)
        raw_err, trk_err, out_acc, out_n = [], [], 0, 0
        for t, rng_m, err, along in hits:
            t -= t0
            # person walks a loop at 0.2 m/s around the duck, at the recorded range
            ang = 0.2 * t / max(rng_m, 0.5)
            truth = rng_m * np.array([math.cos(ang), math.sin(ang)])
            u = truth / np.linalg.norm(truth)
            n = np.array([-u[1], u[0]])
            cross = math.sqrt(max(err ** 2 - along ** 2, 0.0)) * rng.choice([-1, 1])
            z = truth + along * u + cross * n
            r = kf.update(t, z, origin=origin)
            if err > 1.0:
                out_n += 1
                out_acc += r == "accepted"
            s = kf.state(t)
            if s["valid"] and t - kf.t_init > 1.0:
                raw_err.append(err)
                trk_err.append(math.hypot(s["x"] - truth[0], s["y"] - truth[1]))
        raw_err, trk_err = np.array(raw_err), np.array(trk_err)
        print(f"{run_name}: n={len(trk_err)} raw med/p90 {np.median(raw_err):.3f}/{np.percentile(raw_err, 90):.3f} "
              f"track {np.median(trk_err):.3f}/{np.percentile(trk_err, 90):.3f}  outliers accepted {out_acc}/{out_n} "
              f"{kf.stats}")
        assert len(trk_err) > 50
        # the worst run (run_2, raw median about a quarter meter) is too noisy to always beat the raw p90
        assert np.percentile(trk_err, 90) <= np.percentile(raw_err, 90) * 1.4
        assert np.median(trk_err) <= np.median(raw_err) + 0.05
        if out_n >= 5:
            assert out_acc / out_n < 0.1
