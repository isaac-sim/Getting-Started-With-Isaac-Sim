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

"""Copy a COCO set with Gaussian sensor-like noise added to every image. Labels stay the same.

Run (course venv):
  python add_noise.py                                   # held_out -> held_out_noise4, held_out_noise8, held_out_noise16
  python add_noise.py --data ~/microduck/synthetic-data/datasets/held_out --sigma 4 8 16

Sigma is the noise's standard deviation in 8-bit levels (0-255): 4 is a faint grain, 16 is a
visibly grainy low-light camera. Each copy goes next to the source as <name>_noise<sigma>/,
so evaluate.py can score it like any other set:
  python evaluate.py --data ~/microduck/synthetic-data/datasets/held_out ~/microduck/synthetic-data/datasets/held_out_noise8 --model duck=...
"""
import argparse, json, os, shutil
import numpy as np
from PIL import Image

HOME = os.path.expanduser("~/microduck/synthetic-data")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", default=f"{HOME}/datasets/held_out", help="COCO folder (annotations.json + images/)")
    ap.add_argument("--sigma", type=float, nargs="+", default=[4, 8, 16])
    ap.add_argument("--seed", type=int, default=0, help="same seed = same noise every run")
    a = ap.parse_args()

    src = os.path.expanduser(a.data).rstrip("/")
    coco = json.load(open(os.path.join(src, "annotations.json")))
    for sigma in a.sigma:
        out = f"{src}_noise{sigma:g}"
        os.makedirs(os.path.join(out, "images"), exist_ok=True)
        rng = np.random.default_rng(a.seed)
        for im in coco["images"]:
            x = np.asarray(Image.open(os.path.join(src, "images", im["file_name"])).convert("RGB"), np.float32)
            x += rng.normal(0, sigma, x.shape)                       # independent noise per pixel and channel
            Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)).save(
                os.path.join(out, "images", im["file_name"]), quality=95)
        shutil.copy(os.path.join(src, "annotations.json"), out)    # same boxes: noise moves no object
        print(f"{len(coco['images'])} images, sigma {sigma:g}, written to {out}")


if __name__ == "__main__":
    main()
