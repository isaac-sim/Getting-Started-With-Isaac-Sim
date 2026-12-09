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

"""person_kf: constant-velocity Kalman filter for the person the duck follows (pure Python + numpy, no ROS).

Used by person_tracker.py (the ROS 2 node); tested offline by test_person_kf.py. All positions are 2-D floor points
in one fixed frame (odom), times in seconds (sim time).

State [x, y, vx, vy], white-acceleration process noise (q = accel_sd^2). The measurement is a floor point from the
detector's ground-plane ray cast, so its error is mostly *along the camera ray* (range error) and small across it.
When the caller passes the camera origin, R is built in ray coordinates:
    sd_along = along0 + along_k * range       sd_cross = cross0 + cross_k * range
(fitted to the detector's person residuals from earlier runs with a standing person).

Rejecting balls and false hits
  * class: only label "person" is used (the caller passes the label; /person_estimate is person-only already).
  * ball veto: a person point within ball_veto_r of a ball estimate at the same moment is dropped
    (the detector labeled the ball, or a box on the ball, as a person).
  * gate: Mahalanobis d^2 <= gate_chi2 AND innovation <= max_jump. A single jump is rejected; the track coasts.
  * confirmation: a new track (first sighting, or after being lost for > lost_s) needs confirm_n hits within
    confirm_r of each other. If the track is still alive but switch_n hits in a row are gated out and agree with
    each other, the track re-initializes there (the person really is somewhere else).

Track states: "none" (never confirmed), "tracking" (last hit <= coast_s ago), "coasting" (no hit for coast_s..lost_s,
predicted), "lost" (no hit for > lost_s: valid = False, position held at the lost_s prediction).
"""
import math

import numpy as np

DEFAULTS = {
    "accel_sd": 0.3,       # m/s^2, white-acceleration process noise (tuned: stop at a waypoint -> v < 0.1 m/s in ~1 s)
    "along0": 0.04,        # m, along-ray measurement sd at range 0
    "along_k": 0.08,       # m per m of range
    "cross0": 0.03,        # m, across-ray sd at range 0
    "cross_k": 0.015,
    "iso_sd": 0.15,        # m, isotropic sd when no camera origin is given
    "gate_chi2": 11.83,    # Mahalanobis gate, chi2(2 dof) 99.73 %
    "max_jump": 1.0,       # m, hard cap on the innovation whatever the covariance
    "min_gate": 0.3,       # m, innovations below this are always accepted (stops a drifted track rejecting truth)
    "confirm_n": 3,        # hits to start (or restart after lost) a track
    "confirm_r": 0.5,      # m, those hits must lie within this of their median
    "switch_n": 4,         # consecutive gated-out, mutually consistent hits that move the track
    "coast_s": 0.3,        # s without a hit -> "coasting"
    "lost_s": 1.0,         # s without a hit -> "lost" (valid = False); next track needs confirmation
    "init_vel_sd": 0.5,    # m/s, velocity sd at (re)initialization
    "ball_veto_r": 0.2,    # m
    "ball_veto_dt": 0.06,  # s, a ball estimate this close in time counts as "same frame"
    "max_speed": 2.0,      # m/s, clamp on the velocity estimate (a person in this room, never faster)
}


class PersonKF:
    def __init__(self, **params):
        unknown = set(params) - set(DEFAULTS)
        if unknown:
            raise ValueError(f"unknown PersonKF params: {sorted(unknown)}")
        self.p = {**DEFAULTS, **params}
        self.x = None              # state [x, y, vx, vy]
        self.P = None
        self.t = None              # time of the state (last accepted hit)
        self.t_init = None
        self.cand = []             # (t, xy) confirmation candidates (no live track)
        self.rej = []              # (t, xy) consecutive gated-out hits (live track)
        self.balls = []            # (t, xy) recent ball estimates
        self.stats = {"accepted": 0, "class": 0, "ball": 0, "gate": 0, "candidate": 0, "init": 0, "switch": 0,
                      "stale": 0}

    # ---------------------------------------------------------------- helpers
    def _R(self, z, origin, sd_along=None):
        p = self.p
        if origin is None:
            return np.eye(2) * p["iso_sd"] ** 2
        d = np.asarray(z, float) - np.asarray(origin, float)
        r = float(np.hypot(*d))
        if r < 1e-6:
            return np.eye(2) * p["iso_sd"] ** 2
        u = d / r
        U = np.array([[u[0], -u[1]], [u[1], u[0]]])
        along = p["along0"] + p["along_k"] * r
        if sd_along:                                   # the caller's along-ray sd (truncated box), never tighter
            along = max(along, float(sd_along))
        S = np.diag([along ** 2, (p["cross0"] + p["cross_k"] * r) ** 2])
        return U @ S @ U.T

    def _predict(self, dt):
        F = np.eye(4)
        F[0, 2] = F[1, 3] = dt
        q = self.p["accel_sd"] ** 2
        Q1 = q * np.array([[dt ** 3 / 3, dt ** 2 / 2], [dt ** 2 / 2, dt]])
        Q = np.zeros((4, 4))
        Q[np.ix_([0, 2], [0, 2])] = Q1
        Q[np.ix_([1, 3], [1, 3])] = Q1
        return F @ self.x, F @ self.P @ F.T + Q

    def _init(self, t, z, origin, sd_along=None):
        self.x = np.array([z[0], z[1], 0.0, 0.0])
        self.P = np.zeros((4, 4))
        self.P[:2, :2] = self._R(z, origin, sd_along)
        self.P[2, 2] = self.P[3, 3] = self.p["init_vel_sd"] ** 2
        self.t = self.t_init = t
        self.cand, self.rej = [], []

    @staticmethod
    def _consistent(pts, r):
        """pts within r of their median -> (True, median)."""
        a = np.array([q for _, q in pts])
        m = np.median(a, axis=0)
        return bool(np.all(np.hypot(*(a - m).T) <= r)), m

    def age(self, t):
        return math.inf if self.t is None else max(0.0, t - self.t)

    def alive(self, t):
        return self.x is not None and self.age(t) <= self.p["lost_s"]

    # ---------------------------------------------------------------- inputs
    def ball(self, t, xy):
        """A ball estimate (same frame): person points on top of it are vetoed."""
        self.balls = [(tt, q) for tt, q in self.balls if t - tt <= 1.0] + [(t, np.asarray(xy, float))]

    def update(self, t, xy, label="person", origin=None, sd_along=None):
        """One estimate. Returns what happened: accepted | init | switch | candidate | class | ball | gate | stale.

        sd_along (m, optional): the estimate's own along-ray 1-sigma, used when larger than the range model's (the
        perception node sends one for a person box cut by the bottom of the frame, see perception_node.py)."""
        p = self.p
        z = np.asarray(xy, float)
        if label != "person":
            return self._count("class")
        for tb, qb in self.balls:
            if abs(tb - t) <= p["ball_veto_dt"] and np.hypot(*(qb - z)) <= p["ball_veto_r"]:
                return self._count("ball")
        if self.t is not None and t < self.t - 1e-6:
            return self._count("stale")

        if not self.alive(t):                          # no live track: confirm first
            self.cand = [(tt, q) for tt, q in self.cand if t - tt <= p["lost_s"]] + [(t, z)]
            self.cand = self.cand[-p["confirm_n"]:]
            if len(self.cand) >= p["confirm_n"]:
                ok, m = self._consistent(self.cand, p["confirm_r"])
                if ok:
                    self._init(t, z, origin, sd_along)
                    self.x[:2] = m if p["confirm_n"] > 2 else z
                    return self._count("init")
            return self._count("candidate")

        xp, Pp = self._predict(t - self.t)
        H = np.zeros((2, 4))
        H[0, 0] = H[1, 1] = 1.0
        nu = z - H @ xp
        S = H @ Pp @ H.T + self._R(z, origin, sd_along)
        d2 = float(nu @ np.linalg.solve(S, nu))
        jump = float(np.hypot(*nu))
        if (d2 > p["gate_chi2"] and jump > p["min_gate"]) or jump > p["max_jump"]:
            self.rej = [(tt, q) for tt, q in self.rej if t - tt <= p["lost_s"]] + [(t, z)]
            self.rej = self.rej[-p["switch_n"]:]
            if len(self.rej) >= p["switch_n"] and self._consistent(self.rej, p["confirm_r"])[0]:
                self._init(t, z, origin, sd_along)
                return self._count("switch")
            return self._count("gate")
        K = Pp @ H.T @ np.linalg.inv(S)
        self.x = xp + K @ nu
        self.P = (np.eye(4) - K @ H) @ Pp
        self.P = 0.5 * (self.P + self.P.T)
        sp = float(np.hypot(self.x[2], self.x[3]))
        if sp > p["max_speed"]:
            self.x[2:] *= p["max_speed"] / sp
        self.t = t
        self.rej = []
        return self._count("accepted")

    def _count(self, what):
        self.stats[what] += 1
        return what

    # ---------------------------------------------------------------- output
    def state(self, t):
        """Track at time t (prediction from the last hit). dict: valid, state, age, x, y, vx, vy, pos_std."""
        if self.x is None:
            return {"valid": False, "state": "none", "age": None, "x": None, "y": None, "vx": None, "vy": None,
                    "pos_std": None}
        age = self.age(t)
        p = self.p
        if age <= p["coast_s"]:
            st = "tracking"
        elif age <= p["lost_s"]:
            st = "coasting"
        else:
            st = "lost"
        dt = min(age, p["lost_s"])                     # don't extrapolate a lost track forever
        x, P = self._predict(dt)
        return {"valid": st != "lost", "state": st, "age": age, "x": float(x[0]), "y": float(x[1]),
                "vx": float(x[2]), "vy": float(x[3]),
                "pos_std": float(math.sqrt(max(P[0, 0], P[1, 1])))}
