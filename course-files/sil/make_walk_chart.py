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

"""Build the walk-speed chart for SIL 03 from the walk-speed CSV, as an inline SVG figure.

  python3 make_walk_chart.py results/walk_speed_runs.csv ../../docs/_includes/charts/03-walks-by-speed.html

Only rows with vel_delay 1 (the lesson's setting) are drawn. The output is a <figure> that the lesson
includes with a raw html block. Colors come from the Sphinx theme's CSS variables, so the chart follows
light and dark mode. No network, no random numbers: the same CSV always gives the same bytes.
"""
import csv
import sys
from collections import defaultdict
from html import escape

W, H = 640, 360
L, R, T, B = 64, 20, 28, 64          # plot margins
FONT = "var(--pst-font-family-base, sans-serif)"
TEXT = "var(--pst-color-text-base, #1a1a1a)"
MUTED = "var(--pst-color-text-muted, #666)"
GRID = "var(--pst-color-border, #c8c8c8)"
GREEN = "var(--nv-color-green, #76b900)"
RED = "var(--pst-color-danger, #d9534f)"

CAPTION = "Walks that stayed upright, from {n} forward walks of 30 seconds at each speed command."


def load(path):
    runs = defaultdict(list)
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["vel_delay"] == "1":
                runs[r["speed_mps"]].append(float(r["fall_time_s"]) if r["fell"] == "true" else None)
    return dict(sorted(runs.items(), key=lambda kv: float(kv[0])))


def svg(runs):
    n = {len(v) for v in runs.values()}
    assert len(n) == 1, f"every speed needs the same number of runs, got {sorted(n)}"
    n = n.pop()
    speeds = list(runs)
    up = {s: sum(1 for t in runs[s] if t is None) for s in speeds}
    summary = ", ".join(f"{up[s]} of {n} at {float(s):.2f} m/s" for s in speeds)
    title = f"Walks that stayed upright by forward speed command"
    desc = f"Bar chart of {n} 30-second walks per speed. Stayed upright: {summary}."
    pw, ph = W - L - R, H - T - B
    slot = pw / len(speeds)
    bw = min(70.0, slot * 0.6)
    y = lambda v: T + ph - ph * v / n
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="walk-t walk-d" '
         f'style="width:100%;max-width:{W}px;height:auto;display:block;margin:0 auto;font-family:{FONT};background:none">',
         f'<title id="walk-t">{escape(title)}</title>', f'<desc id="walk-d">{escape(desc)}</desc>']
    for v in range(0, n + 1, 1 if n <= 4 else 2):
        o.append(f'<line x1="{L}" y1="{y(v):.1f}" x2="{W - R}" y2="{y(v):.1f}" stroke="{GRID}" stroke-width="1" '
                 f'opacity="{1 if v == 0 else 0.5}"/>')
        o.append(f'<text x="{L - 8}" y="{y(v) + 4:.1f}" text-anchor="end" font-size="13" fill="{MUTED}">{v}</text>')
    o.append(f'<text transform="translate(16 {T + ph / 2:.0f}) rotate(-90)" text-anchor="middle" font-size="14" fill="{TEXT}">'
             f'Walks that stayed upright (of {n})</text>')
    for i, s in enumerate(speeds):
        cx = L + slot * (i + 0.5)
        fell = n - up[s]
        falls = ", ".join(f"{t:.1f} s" for t in sorted(t for t in runs[s] if t is not None))
        tip = f"{float(s):.2f} m/s: {up[s]} of {n} walks stayed upright" + (f"; {fell} fell, at {falls}" if fell else "")
        o.append(f'<g><title>{escape(tip)}</title>')
        if up[s]:
            o.append(f'<rect x="{cx - bw / 2:.1f}" y="{y(up[s]):.1f}" width="{bw:.1f}" height="{y(0) - y(up[s]):.1f}" fill="{GREEN}"/>')
        if fell:
            o.append(f'<rect x="{cx - bw / 2:.1f}" y="{y(n):.1f}" width="{bw:.1f}" height="{y(up[s]) - y(n):.1f}" fill="none" '
                     f'stroke="{RED}" stroke-width="2" stroke-dasharray="5 3"/>')
            o.append(f'<text x="{cx:.1f}" y="{(y(n) + y(up[s])) / 2 + 4:.1f}" text-anchor="middle" font-size="12" fill="{RED}">{fell} fell</text>')
        o.append(f'<text x="{cx:.1f}" y="{y(n) - 8:.1f}" text-anchor="middle" font-size="15" font-weight="bold" fill="{TEXT}">{up[s]} / {n}</text>')
        o.append('</g>')
        o.append(f'<text x="{cx:.1f}" y="{H - B + 20}" text-anchor="middle" font-size="14" fill="{TEXT}">{float(s):.2f}</text>')
    o.append(f'<text x="{L + pw / 2:.0f}" y="{H - 14}" text-anchor="middle" font-size="14" fill="{TEXT}">Forward speed command (m/s)</text>')
    o.append('</svg>')
    return "\n".join(o), n, desc


def main(csv_path, out_path):
    runs = load(csv_path)
    body, n, desc = svg(runs)
    html = (f'<figure class="walk-speed-chart" style="margin:1.5rem 0">\n{body}\n'
            f'<figcaption style="text-align:center;color:{MUTED};font-size:0.9em">{escape(CAPTION.format(n=n))}</figcaption>\n</figure>\n')
    with open(out_path, "w") as f:
        f.write(html)
    print(desc)


if __name__ == "__main__":
    main(*sys.argv[1:3])
