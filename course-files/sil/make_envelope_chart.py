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

"""Build the two SIL 06 charts from the sweep CSV (collect_envelope.py), as inline SVG figures.

  python3 make_envelope_chart.py results/envelope_runs.csv ../../docs/_includes/charts

Writes into OUT_DIR:
  06-envelope.html     pass/fail grid: friction (rows) by speed command (columns), one cell per floor and speed
  06-belief-truth.html bars of the distance the command implies against the distance the simulator measured

Colors come from the Sphinx theme's CSS variables, so the charts follow light and dark mode. No random numbers:
the same CSV always gives the same bytes.
"""
import csv
import os
import sys
from collections import defaultdict
from html import escape

FONT = "var(--pst-font-family-base, sans-serif)"
TEXT = "var(--pst-color-text-base, #1a1a1a)"
MUTED = "var(--pst-color-text-muted, #666)"
GRID = "var(--pst-color-border, #c8c8c8)"
GREEN = "var(--nv-color-green, #76b900)"
AMBER = "var(--pst-color-warning, #f5b041)"
RED = "var(--pst-color-danger, #d9534f)"
INK = "#111"                      # text drawn on top of a colored cell
TRAIN_LOW = 0.5                   # the lowest friction the walker trained on
BELIEF_SPEED = "0.25"             # command shown in the belief-versus-truth chart


def load(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def figure(svg, caption):
    return (f'<figure class="sil-chart" style="margin:1.5rem 0">\n{svg}\n'
            f'<figcaption style="text-align:center;color:{MUTED};font-size:0.9em">{escape(caption)}</figcaption>\n</figure>\n')


def envelope(rows):
    cells = defaultdict(list)
    for r in rows:
        cells[(r["friction"], r["command_mps"])].append(r)
    floors = sorted({r["friction"] for r in rows}, key=lambda x: -float(x))
    speeds = sorted({r["command_mps"] for r in rows}, key=float)
    n = max(len(v) for v in cells.values())
    cw, ch, left, top = 110, 54, 120, 50
    W, H = left + cw * len(speeds) + 24, top + ch * len(floors) + 92
    summary = []
    o = []
    for j, s in enumerate(speeds):
        o.append(f'<text x="{left + cw * (j + 0.5)}" y="{top - 14}" text-anchor="middle" font-size="15" fill="{TEXT}">{float(s):.2f}</text>')
    o.append(f'<text x="{left + cw * len(speeds) / 2}" y="20" text-anchor="middle" font-size="14" fill="{TEXT}">Speed command (m/s)</text>')
    o.append(f'<text transform="translate(18 {top + ch * len(floors) / 2}) rotate(-90)" text-anchor="middle" font-size="14" fill="{TEXT}">Floor friction</text>')
    cut = None
    for i, fr in enumerate(floors):
        y = top + ch * i
        o.append(f'<text x="{left - 10}" y="{y + ch / 2 + 5}" text-anchor="end" font-size="15" fill="{TEXT}">{float(fr):g}</text>')
        if cut is None and float(fr) < TRAIN_LOW:
            cut = y
        for j, s in enumerate(speeds):
            rs = cells.get((fr, s), [])
            if not rs:
                continue
            ok = sum(r["pass"] == "true" for r in rs)
            fell = sum(r["fell"] == "true" for r in rs)
            fill = GREEN if ok == len(rs) else (RED if ok == 0 else AMBER)
            word = "all pass" if ok == len(rs) else ("none pass" if ok == 0 else "some pass")
            why = "" if ok == len(rs) else (f"{fell} fell" if fell else "too slow")
            tip = f"friction {float(fr):g}, command {float(s):.2f} m/s: {ok} of {len(rs)} walks passed" + (f", {fell} fell" if fell else "")
            summary.append(f"{float(fr):g}/{float(s):.2f}: {ok} of {len(rs)}")
            x = left + cw * j
            o.append(f'<g><title>{escape(tip)}</title><rect x="{x + 2}" y="{y + 2}" width="{cw - 4}" height="{ch - 4}" rx="4" fill="{fill}"/>'
                     f'<text x="{x + cw / 2}" y="{y + ch / 2 + (1 if why else 6)}" text-anchor="middle" font-size="17" font-weight="bold" fill="{INK}">{ok} of {len(rs)}</text>'
                     + (f'<text x="{x + cw / 2}" y="{y + ch / 2 + 17}" text-anchor="middle" font-size="12" fill="{INK}">{why}</text>' if why else "")
                     + '</g>')
    if cut is not None:
        o.append(f'<line x1="{left - 4}" y1="{cut}" x2="{left + cw * len(speeds)}" y2="{cut}" stroke="{TEXT}" stroke-width="2" stroke-dasharray="6 4"/>')
        for k, line in enumerate(("Above the dashed line: floors inside the training friction range (0.5 to 1.3).",
                                  "Below it: floors the walker never trained on.")):
            o.append(f'<text x="{left + cw * len(speeds) / 2}" y="{top + ch * len(floors) + 22 + 16 * k}" text-anchor="middle" font-size="13" fill="{MUTED}">{line}</text>')
    ly = top + ch * len(floors) + 68
    for k, (c, t) in enumerate([(GREEN, "every walk passed"), (AMBER, "some passed"), (RED, "none passed")]):
        lx = left + 10 + k * 150
        o.append(f'<rect x="{lx}" y="{ly - 12}" width="16" height="16" rx="3" fill="{c}"/><text x="{lx + 24}" y="{ly + 1}" font-size="13" fill="{TEXT}">{t}</text>')
    desc = (f"Grid of pass counts out of {n} walks for each floor friction and speed command. " + "; ".join(summary) + ".")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="env-t env-d" '
           f'style="width:100%;max-width:{W}px;height:auto;display:block;margin:0 auto;font-family:{FONT};background:none">'
           f'<title id="env-t">Operating envelope: walks that passed by floor friction and speed command</title>'
           f'<desc id="env-d">{escape(desc)}</desc>\n' + "\n".join(o) + "\n</svg>")
    return figure(svg, f"Pass count out of {n} seeded 30-second walks for each floor and speed command. Rows are the floors we ran, not to scale."), desc


def belief(rows):
    by = defaultdict(list)
    for r in rows:
        if r["command_mps"] == BELIEF_SPEED and r["true_m"] and r["fell"] == "false":
            by[r["friction"]].append(float(r["true_m"]))
    floors = sorted(by, key=lambda x: -float(x))
    implied = float(BELIEF_SPEED) * 25
    W, left, right, top, rh = 640, 90, 24, 40, 40
    H = top + rh * len(floors) + 60
    pw = W - left - right
    x = lambda m: left + pw * m / 8.0
    o = []
    for m in range(0, 9, 2):
        o.append(f'<line x1="{x(m):.1f}" y1="{top - 6}" x2="{x(m):.1f}" y2="{top + rh * len(floors)}" stroke="{GRID}" opacity="0.6"/>')
        o.append(f'<text x="{x(m):.1f}" y="{top + rh * len(floors) + 18}" text-anchor="middle" font-size="13" fill="{MUTED}">{m}</text>')
    o.append(f'<text x="{left + pw / 2}" y="{H - 10}" text-anchor="middle" font-size="14" fill="{TEXT}">Distance in the 25 s after the first 5 s (m)</text>')
    o.append(f'<text x="{x(implied):.1f}" y="{top - 14}" text-anchor="middle" font-size="13" fill="{TEXT}">the command says {implied:.1f} m</text>')
    o.append(f'<line x1="{x(implied):.1f}" y1="{top - 8}" x2="{x(implied):.1f}" y2="{top + rh * len(floors)}" stroke="{TEXT}" stroke-width="2" stroke-dasharray="6 4"/>')
    parts = []
    for i, fr in enumerate(floors):
        v = sum(by[fr]) / len(by[fr])
        y = top + rh * i
        parts.append(f"{float(fr):g}: {v:.1f} m")
        o.append(f'<text x="{left - 10}" y="{y + rh / 2 + 5}" text-anchor="end" font-size="14" fill="{TEXT}">{float(fr):g}</text>')
        o.append(f'<g><title>friction {float(fr):g}: the simulator measured {v:.1f} m, the command implies {implied:.1f} m</title>'
                 f'<rect x="{left}" y="{y + 7}" width="{x(v) - left:.1f}" height="{rh - 14}" fill="{GREEN}"/>'
                 f'<text x="{left + 8}" y="{y + rh / 2 + 5}" font-size="13" font-weight="bold" fill="{INK}">{v:.1f} m</text></g>')
    o.append(f'<text transform="translate(16 {top + rh * len(floors) / 2}) rotate(-90)" text-anchor="middle" font-size="14" fill="{TEXT}">Floor friction</text>')
    desc = f"Bars of the distance the simulator measured at a {BELIEF_SPEED} m/s command, by floor friction, against the {implied:.1f} m the command implies. " + "; ".join(parts) + "."
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="bel-t bel-d" '
           f'style="width:100%;max-width:{W}px;height:auto;display:block;margin:0 auto;font-family:{FONT};background:none">'
           f'<title id="bel-t">Distance the command implies against the distance the simulator measured</title>'
           f'<desc id="bel-d">{escape(desc)}</desc>\n' + "\n".join(o) + "\n</svg>")
    return figure(svg, f"Mean ground-truth distance over the seeded walks that stayed upright, at a {BELIEF_SPEED} m/s command. The duck's command says {implied:.1f} m on every floor."), desc


if __name__ == "__main__":
    rows = load(sys.argv[1])
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    for name, fn in (("06-envelope.html", envelope), ("06-belief-truth.html", belief)):
        html, desc = fn(rows)
        with open(os.path.join(out, name), "w") as f:
            f.write(html)
        print(desc)
