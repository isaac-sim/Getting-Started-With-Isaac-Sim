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

"""Draw the saved boxes over the frames and print each ball's box size (lesson 02).

Run (course venv):
  python overlay.py ~/microduck/synthetic-data/datasets/labeled50
  python overlay.py RUN_DIR [--classes ball,person] [--sheet 12]

RUN_DIR is a BasicWriter folder (rgb_XXXX.png + bounding_box_2d_tight_*.npy/json). For each frame it writes
RUN_DIR/overlay/overlay_XXXX.png with every box, its class and its size in pixels, and one contact sheet
RUN_DIR/overlay/contact_sheet.png. If RUN_DIR has params.jsonl (render_first.py writes it), each ball's
distance from the camera is printed too, next to the size a ball that big should have at that distance.
"""
import argparse, glob, json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

COLOURS = {"ball": (255, 140, 0), "person": (40, 160, 255)}


def load_boxes(folder, tag):
    rows = np.load(os.path.join(folder, f"bounding_box_2d_tight_{tag}.npy"))
    labels = json.load(open(os.path.join(folder, f"bounding_box_2d_tight_labels_{tag}.json")))
    paths = json.load(open(os.path.join(folder, f"bounding_box_2d_tight_prim_paths_{tag}.json")))
    out = []
    for r, p in zip(rows, paths):
        cls = labels.get(str(int(r["semanticId"])), {}).get("class", "?")
        x0, y0, x1, y1 = (int(r[k]) for k in ("x_min", "y_min", "x_max", "y_max"))
        out.append({"cls": cls, "prim": p, "box": (x0, y0, x1, y1), "w": x1 - x0 + 1, "h": y1 - y0 + 1})
    return out


def expected_px(diameter_m, dist_m, width, hfov_deg):
    """Pinhole camera: size in pixels = focal length in pixels * diameter / distance."""
    f_px = (width / 2) / math.tan(math.radians(hfov_deg) / 2)
    return f_px * diameter_m / dist_m


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("run")
    ap.add_argument("--classes", default="ball,person", help="classes to draw")
    ap.add_argument("--sheet", type=int, default=12, help="frames on the contact sheet")
    a = ap.parse_args()
    run = os.path.expanduser(a.run)
    keep = a.classes.split(",")
    out = os.path.join(run, "overlay")
    os.makedirs(out, exist_ok=True)
    params = {}
    if os.path.exists(os.path.join(run, "params.jsonl")):
        for line in open(os.path.join(run, "params.jsonl")):
            p = json.loads(line)
            params[p["frame"]] = p
    font = ImageFont.load_default()
    tiles = []
    print("frame  prim                  box w x h px  distance  expected px")
    for f in sorted(glob.glob(os.path.join(run, "rgb_*.png"))):
        tag = os.path.basename(f)[4:-4]
        img = Image.open(f).convert("RGB")
        d = ImageDraw.Draw(img)
        p = params.get(int(tag), {})
        balls = p.get("balls", [])
        if isinstance(balls, dict):          # generate.py writes {"count": n, "list": [...]}
            balls = balls["list"]
        balls = {b["prim"]: b for b in balls if "prim" in b}
        for b in load_boxes(run, tag):
            if b["cls"] not in keep:
                continue
            c = COLOURS.get(b["cls"], (255, 255, 255))
            d.rectangle(b["box"], outline=c, width=2)
            text = f"{b['cls']} {b['w']}x{b['h']}"
            ty = b["box"][1] - 12 if b["box"][1] >= 12 else b["box"][3] + 2
            d.rectangle((b["box"][0], ty, b["box"][0] + 6 * len(text) + 2, ty + 11), fill=c)
            d.text((b["box"][0] + 1, ty), text, fill=(0, 0, 0), font=font)
            if b["cls"] == "ball":
                info = balls.get(b["prim"])
                if info and "hfov_deg" in p:
                    exp = expected_px(info["diameter_m"], info["dist_m"], p["width"], p["hfov_deg"])
                    print(f"{tag}   {b['prim'][-20:]:20s}  {b['w']:3d} x {b['h']:3d}   {info['dist_m']:5.2f} m    {exp:5.1f}")
                else:
                    print(f"{tag}   {b['prim'][-20:]:20s}  {b['w']:3d} x {b['h']:3d}")
        img.save(os.path.join(out, f"overlay_{tag}.png"))
        if len(tiles) < a.sheet:
            tiles.append(img)
    if tiles:
        w, h = tiles[0].size
        cols = 3 if len(tiles) > 4 else len(tiles)
        rows = math.ceil(len(tiles) / cols)
        sheet = Image.new("RGB", (cols * w, rows * h), (0, 0, 0))
        for k, t in enumerate(tiles):
            sheet.paste(t, ((k % cols) * w, (k // cols) * h))
        sheet.save(os.path.join(out, "contact_sheet.png"))
    print(f"Wrote {len(glob.glob(os.path.join(out, 'overlay_*.png')))} overlays and contact_sheet.png to {out}")


if __name__ == "__main__":
    main()
