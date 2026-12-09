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

"""Plot two detectors' training curves side by side: training loss and validation loss per epoch.

Run (course venv, needs matplotlib):
  venv/bin/python scripts/plot_training.py --run randomized=training/train_log_randomized_lighting.jsonl fixed=training/train_log_fixed_lighting.jsonl   (from ~/microduck/synthetic-data)
  python plot_training.py --run NAME=train_log.jsonl [NAME=...] [--out curves.png]

train_log.jsonl has one line per epoch: {"epoch", "train_loss", "val_loss", "min"} (min = wall minutes so far).
The validation loss is computed on 5% of the training frames held back from training; the saved
'best' checkpoint is the epoch with the lowest validation loss (marked with a dot).
"""
import argparse, json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HOME = os.path.expanduser("~/microduck/synthetic-data")
COLORS = {"randomized": "#1f77b4", "fixed": "#d62728"}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run", nargs="+", default=[f"randomized={HOME}/runs/det_randomized_lighting/train_log.jsonl",
                                                  f"fixed={HOME}/runs/det_fixed_lighting/train_log.jsonl"])
    ap.add_argument("--labels", nargs="*", default=["Randomized lighting", "Fixed lighting"])
    ap.add_argument("--out", default=f"{HOME}/results/training_curves.png")
    a = ap.parse_args()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2), dpi=130)
    for k, spec in enumerate(a.run):
        name, path = spec.split("=", 1)
        log = [json.loads(line) for line in open(os.path.expanduser(path))]
        ep = [r["epoch"] + 1 for r in log]                       # count epochs from 1
        label = a.labels[k] if k < len(a.labels) else name
        c = COLORS.get(name)
        ax1.plot(ep, [r["train_loss"] for r in log], color=c, label=label)
        ax2.plot(ep, [r["val_loss"] for r in log], color=c, label=label)
        best = min(log, key=lambda r: r["val_loss"])
        ax2.plot(best["epoch"] + 1, best["val_loss"], "o", color=c, ms=7)
        ax2.text(0.97, 0.05 + 0.07 * k, f"{label} best: epoch {best['epoch'] + 1}, val loss {best['val_loss']:.2f}",
                 transform=ax2.transAxes, ha="right", color=c, fontsize=9)
        print(f"{name}: {len(log)} epochs, best epoch {best['epoch'] + 1} (val loss {best['val_loss']:.3f}), "
              f"last val loss {log[-1]['val_loss']:.3f}, {log[-1]['min']:.0f} min")
    ax1.set_yscale("log")
    ax1.set_title("Training loss (log scale)")
    ax2.set_title("Validation loss (held-back 5% of training frames)")
    ax2.set_ylim(1.4, 3.0)
    for ax in (ax1, ax2):
        ax.set_xlabel("epoch"); ax.grid(alpha=0.3); ax.legend()
    fig.tight_layout()
    os.makedirs(os.path.dirname(os.path.expanduser(a.out)) or ".", exist_ok=True)
    fig.savefig(os.path.expanduser(a.out))
    print(f"Wrote {a.out}")


if __name__ == "__main__":
    main()
