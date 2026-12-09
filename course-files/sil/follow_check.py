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

"""follow_check: score one follow run from the simulator's truth.

  python3 follow_check.py RUN_DIR [--out RUN_DIR/follow_check.json] [--skip 10] [--mode gt|detector]
  python3 follow_check.py --table runs/*/follow_check.json     (markdown summary table)

Same idea as delivery_check.py (score from truth, not from the robot's own view), but offline: it reads the files a
follow run leaves in RUN_DIR:
  trace.json           sim_demo.py, every 50 Hz tick: duck x, y, yaw, gz; the person's truth px, py, pvx, pvy and
                       pstate (WALK | PAUSE | ...)
  result.json          sim_demo.py: seed, sim_s, fell_at
  follow_NAME.jsonl    the /follow/state log (10 Hz, launch argument follow_out:=): state
                       (following | holding | too-close | searching), track

Metrics (distance = duck base to the person's feet, on the floor; scored after --skip s, the initial catch-up from
the 1.4 m start, except falls and contacts, which count over the whole run):
  dist_mean, dist_p90 (and p10, p50, min)        m
  in_band_pct                                    % of scored time with 0.5 <= distance <= 1.2 m (--band-hi: top edge)
  in_target_0.7_0.9_pct                          % of scored time inside the controller's own 0.7-0.9 m band
  lost_s, lost_pct                               time /follow/state says `searching` (no usable track)
  fell_at                                        sim s (gz > -0.5 or base below 6 cm), null = no fall
  contact_s, contacts                            time with distance < --contact (0.3 m: duck half-length ~0.1 m +
                                                 the person's foot/leg radius) and the number of separate episodes
  turns, reacquired                              one "turn" per waypoint departure (the person pauses, turns and walks
                                                 off on a new heading). Re-acquired = after the departure and before the
                                                 next arrival, the duck has a `tracking` track, is not searching, and the
                                                 truth bearing is inside the camera's half-FOV (0.54 rad) for 1 s
                                                 straight. reacq_s = departure -> start of that 1 s.
Pass marks: detector: no fall, no contact, in band >= 70 %, every turn re-acquired; gt: in band >= 85 % (plus the same
three). A run shorter than 120 s of sim time, without a fall, is reported as short and fails.
Plain Python, no numpy.
"""
import argparse
import bisect
import glob
import json
import math
import os

HALF_FOV = 0.54


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def pct(sorted_vals, q):
    if not sorted_vals:
        return None
    return round(sorted_vals[min(len(sorted_vals) - 1, int(q * len(sorted_vals)))], 3)


def load_trace(run):
    """RUN_DIR/trace.json, written by sim_demo.py (50 Hz ticks)."""
    return json.load(open(os.path.join(run, "trace.json")))


def check(run, skip=10.0, contact=0.3, mode=None, band_hi=1.2):
    tr = load_trace(run)
    res = json.load(open(os.path.join(run, "result.json")))
    rows = [r for r in tr if "px" in r and r.get("pstate") not in (None, "LOADING")]
    name = os.path.basename(run.rstrip("/"))
    if mode is None:   # pass --mode; without it the run name decides ("det" in it = detector)
        mode = "detector" if "det" in name else "gt"
    dt = 0.02
    # follow state log (sim time; the trace's t is sim time minus the first tick, < 0.05 s apart: ignored)
    st = []
    for f in glob.glob(os.path.join(run, "follow_*.jsonl")):
        if f.endswith(("_det.jsonl", "_odom.jsonl")):   # detector box log / odom_dr pose log, not /follow/state
            continue
        st = [json.loads(x) for x in open(f) if x.strip()]
    st = [s for s in st if not s.get("settle")]
    st_t = [s["t"] for s in st]

    def state_at(t):
        if not st:
            return None
        i = bisect.bisect_right(st_t, t) - 1
        return st[i] if i >= 0 and t - st_t[i] < 0.5 else None

    dist = [(r["t"], math.hypot(r["px"] - r["x"], r["py"] - r["y"])) for r in rows]
    scored = sorted(d for t, d in dist if t >= skip)
    fell_at = res.get("fell_at")
    for r in tr:
        if fell_at is None and (r["gz"] > -0.5 or r["z"] < 0.06):
            fell_at = r["t"]
    # contacts
    cont = [d < contact for _, d in dist]
    episodes = sum(1 for i, c in enumerate(cont) if c and (i == 0 or not cont[i - 1]))
    # lost
    lost = [s for s in st if s["state"] == "searching"]
    lost_s = round(0.1 * len(lost), 1)       # log is every 5th 50 Hz tick
    # turns: PAUSE -> WALK transitions of the walker
    deps, arrs = [], []
    for a, b in zip(rows, rows[1:]):
        if a["pstate"] == "PAUSE" and b["pstate"] == "WALK":
            deps.append(b["t"])
        if a["pstate"] == "WALK" and b["pstate"] == "PAUSE":
            arrs.append(b["t"])
    t_end = rows[-1]["t"] if rows else 0.0
    turns = []
    for td in deps:
        nxt = [a for a in arrs if a > td]
        t_lim = nxt[0] if nxt else t_end
        if fell_at is not None and td >= fell_at:
            break
        ok_since, got, lost_in = None, None, False
        for r in rows:
            if r["t"] < td or r["t"] > t_lim:
                continue
            s = state_at(r["t"])
            if s and s["state"] == "searching":
                lost_in = True
            bearing = wrap(math.atan2(r["py"] - r["y"], r["px"] - r["x"]) - r["yaw"])
            good = s is not None and s["state"] != "searching" and s.get("track") == "tracking" and abs(bearing) < HALF_FOV
            if good:
                ok_since = r["t"] if ok_since is None else ok_since
                if r["t"] - ok_since >= 1.0:
                    got = ok_since
                    break
            else:
                ok_since = None
        complete = bool(nxt) or (t_end - td) >= 10.0     # a departure in the last 10 s with no outcome is not scored
        turns.append({"t": round(td, 2), "reacquired": got is not None, "reacq_s": None if got is None else round(got - td, 2),
                      "searched": lost_in, "scored": complete or got is not None})
    scored_turns = [x for x in turns if x["scored"]]
    in_band = 100.0 * sum(0.5 <= d <= band_hi for d in scored) / max(len(scored), 1)
    out = {"run": name, "mode": mode, "seed": res.get("seed"), "sim_s": res.get("sim_s"), "scored_from_s": skip,
           "fell_at": fell_at,
           "dist_mean": round(sum(scored) / len(scored), 3) if scored else None, "dist_p10": pct(scored, 0.1),
           "dist_p50": pct(scored, 0.5), "dist_p90": pct(scored, 0.9),
           "dist_min": round(min(d for _, d in dist), 3),
           "in_band_pct": round(in_band, 1), "band_m": [0.5, band_hi],
           "in_target_0.7_0.9_pct": round(100.0 * sum(0.7 <= d <= 0.9 for d in scored) / max(len(scored), 1), 1),
           "contact_m": contact, "contact_s": round(dt * sum(cont), 2), "contacts": episodes,
           "under_0.45_s": round(dt * sum(d < 0.45 for _, d in dist), 2),
           "lost_s": lost_s, "lost_pct": round(100.0 * len(lost) / max(len(st), 1), 1),
           "state_pct": {k: round(100.0 * sum(s["state"] == k for s in st) / max(len(st), 1), 1)
                         for k in ("following", "holding", "too-close", "searching")},
           "turns": len(scored_turns), "reacquired": sum(x["reacquired"] for x in scored_turns),
           "reacq_s_max": max([x["reacq_s"] for x in scored_turns if x["reacq_s"] is not None], default=None),
           "turn_detail": turns}
    full = sim_ok = (res.get("sim_s") or 0) >= 120.0 or fell_at is not None
    fails = []
    if not sim_ok:
        fails.append(f"short run ({res.get('sim_s')} s)" + (" ABORTED by Kit, not a duck failure" if res.get("aborted") else ""))
    out["aborted"] = res.get("aborted")
    out["floor"] = "simready" if res.get("simready_floor") else "fallback-plane"
    if fell_at is not None:
        fails.append(f"fell at {fell_at} s")
    if out["contact_s"] > 0:
        fails.append(f"contact {out['contact_s']} s")
    if out["reacquired"] < out["turns"]:
        fails.append(f"re-acquired {out['reacquired']}/{out['turns']} turns")
    band = 70.0 if mode == "detector" else 85.0
    if in_band < band:
        fails.append(f"in band {out['in_band_pct']} % < {band:g} %")
    out["pass"] = full and not fails
    out["fails"] = fails
    return out


def table(files):
    rows = [json.load(open(f)) for f in files]
    rows.sort(key=lambda r: (r["mode"], r["run"]))
    print("| run | mode | floor | seed | sim s | fell | in band % | mean m | p90 m | min m | contact s | lost s | turns re-acq | worst re-acq s | pass |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        print(f"| {r['run']} | {r['mode']} | {r.get('floor', '?')} | {r['seed']} | {r['sim_s']} | {r['fell_at'] or 'no'} | {r['in_band_pct']} | "
              f"{r['dist_mean']} | {r['dist_p90']} | {r['dist_min']} | {r['contact_s']} | {r['lost_s']} | "
              f"{r['reacquired']}/{r['turns']} | {r['reacq_s_max']} | {'PASS' if r['pass'] else 'FAIL: ' + '; '.join(r['fails'])} |")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("run", nargs="*")
    ap.add_argument("--out", default="")
    ap.add_argument("--skip", type=float, default=10.0, help="s of sim time not scored for distance (catch-up)")
    ap.add_argument("--contact", type=float, default=0.3, help="m, duck base to person feet: below = contact")
    ap.add_argument("--band-hi", type=float, default=1.2,
                    help="m, top of the scored band (default 1.2)")
    ap.add_argument("--mode", choices=("gt", "detector"), default=None,
                    help="which pass mark to use; default: detector if 'det' is in the run name, else gt")
    ap.add_argument("--table", action="store_true", help="args are follow_check.json files: print a markdown table")
    a = ap.parse_args()
    if a.table:
        table(a.run)
    else:
        r = check(a.run[0], a.skip, a.contact, a.mode, a.band_hi)
        s = json.dumps(r, indent=1)
        if a.out:
            open(a.out, "w").write(s + "\n")
        print(s)
