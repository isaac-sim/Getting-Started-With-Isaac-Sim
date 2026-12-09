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

"""A stand-in for the real camera's noise, and a gray-card meter to measure any camera's noise.

Run (course venv):
  python sensor_profile.py apply --data ~/microduck/synthetic-data/datasets/held_out --profile real_like
  python sensor_profile.py meter FRAME.jpg [FRAME.jpg ...]       # noise sigma on the central patch

The profile models a small rolling-shutter sensor: noise grows with brightness (photon shot noise)
on top of a constant floor (read noise), in 8-bit levels:  sigma(level) = sqrt(READ**2 + GAIN * level).
`apply` writes <data>_<profile>/ next to the source with the same labels. We use it only to build
the held-out stand-in for a real camera. Sim training frames get their noise from the renderer instead
(`generate.py --grain`), so the two noise models differ, as a sim and a real sensor would.
"""
import argparse, json, os, shutil
import numpy as np
from PIL import Image

PROFILES = {                      # READ (levels), GAIN (levels per level)
    "real_like": (4.0, 0.70),     # sigma 9.9 at level 128
    "real_like2": (6.0, 1.60),    # a worse, darker-room module: sigma 15.1 at level 128
}


def sigma_at(profile, level):
    read, gain = PROFILES[profile]
    return float(np.sqrt(read ** 2 + gain * level))


def add_sensor_noise(x, profile, rng):
    """x: float32 image in 0..255. Returns the noisy float image."""
    read, gain = PROFILES[profile]
    return x + rng.normal(0, 1, x.shape) * np.sqrt(read ** 2 + gain * np.clip(x, 0, 255))


def meter(path, patch=(160, 80)):
    """Noise sigma of a flat patch: std of the patch after removing its mean, averaged over channels."""
    x = np.asarray(Image.open(path).convert("RGB"), np.float32)
    h, w, _ = x.shape
    y0, x0 = (h - patch[1]) // 2, (w - patch[0]) // 2
    p = x[y0:y0 + patch[1], x0:x0 + patch[0]]
    return float(p.mean()), float(p.reshape(-1, 3).std(0).mean())


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("apply")
    a.add_argument("--data", required=True)
    a.add_argument("--profile", choices=sorted(PROFILES), default="real_like")
    a.add_argument("--seed", type=int, default=0)
    m = sub.add_parser("meter")
    m.add_argument("frames", nargs="+")
    args = ap.parse_args()
    if args.cmd == "meter":
        for f in args.frames:
            mean, s = meter(f)
            print(f"{os.path.basename(f)}  level {mean:6.1f}  sigma {s:5.2f}")
        return
    src = os.path.expanduser(args.data).rstrip("/")
    coco = json.load(open(os.path.join(src, "annotations.json")))
    out = f"{src}_{args.profile}"
    os.makedirs(os.path.join(out, "images"), exist_ok=True)
    rng = np.random.default_rng(args.seed)
    for im in coco["images"]:
        x = np.asarray(Image.open(os.path.join(src, "images", im["file_name"])).convert("RGB"), np.float32)
        y = np.clip(add_sensor_noise(x, args.profile, rng), 0, 255).astype(np.uint8)
        Image.fromarray(y).save(os.path.join(out, "images", im["file_name"]), quality=95)
    shutil.copy(os.path.join(src, "annotations.json"), out)
    print(f"{len(coco['images'])} images, profile {args.profile}, written to {out}")


if __name__ == "__main__":
    main()
