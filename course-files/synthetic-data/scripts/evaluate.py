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

"""Score ONNX detectors on labeled head-camera frames: recall and precision per class, by box size.

Run (course venv):
  python evaluate.py --data ~/microduck/synthetic-data/datasets/held_out --model randomized=~/microduck/synthetic-data/models/duck_ball_person_randomized_lighting.onnx
  python evaluate.py --data DIR [DIR ...] --model NAME=FILE.onnx [NAME=FILE.onnx ...] [--thr 0.5] [--limit 200]

A dataset folder holds annotations.json (COCO: ball = 1, person = 2) and images/.
A box counts as a hit when it overlaps a labeled box by IoU >= 0.5 and its score is >= --thr.
The COCO-pretrained detector (rtdetr_v2_r18_coco.onnx) has 80 outputs; its 'sports ball' and
'person' outputs are read as ball and person. Detections are saved to --dets for bootstrap.py and misses.py.
"""
import argparse, json, os, sys, time
import numpy as np
from PIL import Image

COCO_MAP = {32: 1, 0: 2}            # COCO 'sports ball' -> ball, 'person' -> person
SIZE_BINS = [("<16 px", 0, 16), ("16-32", 16, 32), ("32-64", 32, 64), (">=64", 64, 1e9)]


def load_set(d, limit=0):
    coco = json.load(open(os.path.join(d, "annotations.json")))
    ims = coco["images"][:limit] if limit else coco["images"]
    keep = {im["id"] for im in ims}
    gts = {}
    for a in coco["annotations"]:
        if a["image_id"] in keep:
            gts.setdefault(a["image_id"], []).append(a)
    return ims, gts


class Detector:
    """Runs one ONNX detector. device 'auto' uses the GPU when onnxruntime-gpu can, else the CPU."""
    def __init__(self, path, device="auto", threads=0):
        import onnxruntime as ort
        if device != "cpu" and hasattr(ort, "preload_dlls"):
            try:
                ort.preload_dlls()          # finds pip-installed CUDA libraries, if any
            except Exception:
                pass
        prov = ["CPUExecutionProvider"]
        if device != "cpu" and "CUDAExecutionProvider" in ort.get_available_providers():
            prov.insert(0, "CUDAExecutionProvider")
        ort.set_default_logger_severity(3)  # hide onnxruntime's warnings
        opt = ort.SessionOptions()
        if threads:
            opt.intra_op_num_threads = threads
        self.s = ort.InferenceSession(os.path.expanduser(path), opt, providers=prov)
        self.device = "gpu" if self.s.get_providers()[0] == "CUDAExecutionProvider" else "cpu"

    def __call__(self, img):
        W, H = img.size
        x = np.asarray(img.convert("RGB").resize((640, 640), Image.BILINEAR), np.float32) / 255.0
        logits, boxes = self.s.run(None, {"pixel_values": x.transpose(2, 0, 1)[None]})
        prob = 1 / (1 + np.exp(-logits[0]))
        lab, sc = prob.argmax(-1), prob.max(-1)
        out = []
        for l, s, (cx, cy, w, h) in zip(lab, sc, boxes[0]):
            cat = COCO_MAP.get(int(l)) if prob.shape[-1] > 2 else int(l) + 1
            if cat is None or s < 0.01:
                continue
            out.append({"category_id": cat, "score": float(s),
                        "bbox": [float((cx - w / 2) * W), float((cy - h / 2) * H), float(w * W), float(h * H)]})
        return out


def iou(a, b):
    ix = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    i = ix * iy
    return i / (a[2] * a[3] + b[2] * b[3] - i + 1e-9)


def match(ims, gts, dets, cid, thr, iou_thr=0.5):
    """Greedy matching at one score threshold, highest score first. Returns per-box hit flags."""
    rows, fp = [], 0
    for im in ims:
        g = [a for a in gts.get(im["id"], []) if a["category_id"] == cid]
        p = sorted([d for d in dets.get(im["id"], []) if d["category_id"] == cid and d["score"] >= thr],
                   key=lambda d: -d["score"])
        hit = [False] * len(g)
        for d in p:
            best, bj = 0, -1
            for j, a in enumerate(g):
                if not hit[j]:
                    v = iou(d["bbox"], a["bbox"])
                    if v > best:
                        best, bj = v, j
            if best >= iou_thr:
                hit[bj] = True
            else:
                fp += 1
        rows += [(im, a, h) for a, h in zip(g, hit)]
    return rows, fp


def summarize(ims, gts, dets, thr):
    res = {}
    for cid, name in ((1, "ball"), (2, "person")):
        rows, fp = match(ims, gts, dets, cid, thr)
        tp = sum(h for _, _, h in rows)
        r = {"n": len(rows), "recall": tp / max(1, len(rows)), "precision": tp / max(1, tp + fp), "false_alarms": fp}
        if cid == 1:
            for bn, lo, hi in SIZE_BINS:
                sel = [h for _, a, h in rows if lo <= max(a["bbox"][2:]) < hi]
                r[bn] = (sum(sel) / len(sel) if sel else None, len(sel))
        res[name] = r
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", nargs="+", required=True)
    ap.add_argument("--model", nargs="+", required=True, help="NAME=FILE.onnx")
    ap.add_argument("--thr", type=float, default=0.5)
    ap.add_argument("--limit", type=int, default=0, help="score only the first N frames of each set")
    ap.add_argument("--dets", default="~/microduck/synthetic-data/results", help="folder for saved detections")
    ap.add_argument("--reuse", action="store_true", help="re-score saved detections instead of running the model")
    ap.add_argument("--device", default="auto", choices=["auto", "cpu", "gpu"], help="where to run the model")
    ap.add_argument("--threads", type=int, default=0, help="CPU threads for the model (0 = onnxruntime default)")
    a = ap.parse_args()
    out_dir = os.path.expanduser(a.dets); os.makedirs(out_dir, exist_ok=True)
    table = {}
    for spec in a.model:
        name, path = spec.split("=", 1)
        det = None
        for d in a.data:
            d = os.path.expanduser(d).rstrip("/"); sname = os.path.basename(d)
            ims, gts = load_set(d, a.limit)
            f = os.path.join(out_dir, f"dets_{name}_{sname}.json")
            if a.reuse and os.path.exists(f):
                saved = json.load(open(f))
                dets = {int(k): v for k, v in saved.items()}
            else:
                det = det or Detector(path, a.device, a.threads)
                dets = {}
                t0 = time.time()
                for k, im in enumerate(ims):
                    dets[im["id"]] = det(Image.open(os.path.join(d, "images", im["file_name"])))
                    if k % 100 == 0:
                        print(f"  {name} {sname} {k}/{len(ims)}", file=sys.stderr, flush=True)
                dt = time.time() - t0
                print(f"  {name} {sname}: {len(ims)} frames in {dt:.0f} s on {det.device} "
                      f"({1000 * dt / max(1, len(ims)):.0f} ms per frame)", file=sys.stderr, flush=True)
                json.dump(dets, open(f, "w"))
            r = summarize(ims, gts, dets, a.thr)
            table[(name, sname)] = r
            b, p = r["ball"], r["person"]
            bins = "  ".join(f"{bn} {v:.2f} (n {n})" if v is not None else f"{bn} - (n 0)" for bn, (v, n) in
                             ((bn, b[bn]) for bn, _, _ in SIZE_BINS))
            print(f"{name:10s} {sname:10s} frames {len(ims):5d} | ball recall {b['recall']:.3f} precision {b['precision']:.3f} "
                  f"false {b['false_alarms']:4d} (n {b['n']}) | person recall {p['recall']:.3f} precision {p['precision']:.3f} "
                  f"(n {p['n']})\n{'':22s}ball recall by box size: {bins}", flush=True)
    json.dump({f"{k[0]}/{k[1]}": v for k, v in table.items()}, open(os.path.join(out_dir, "metrics.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
