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

"""Ball/person detector: RT-DETRv2-R18 (the duck's detector; the same contract as the lighting-comparison detectors) behind one small class.

Backends, picked at start-up:
  tensorrt     TensorRT engine (FP16) via the TensorRT Python API + cuda-python. Default in the
               Isaac ROS container; builds the .plan from the ONNX on first use if it's missing.
  onnxruntime  ONNX Runtime, CPU (or CUDA if onnxruntime-gpu is installed). Fallback and for
               machines without TensorRT.

Model contract (detector/export_onnx.py): input `pixel_values` [1,3,640,640] RGB 0..1, the
whole frame stretched to a square (no letterbox, no mean/std), as in training. Outputs
`logits` [1,300,2] (sigmoid -> ball, person scores) and `pred_boxes` [1,300,4] cx,cy,w,h 0..1.
"""
import os
import time

import numpy as np

CLASSES = ["ball", "person"]
SIZE = 640
# Folders searched for a short model name, in order: $DUCK_MODELS, ./models, then the course folders on the
# workstation (~/microduck) and inside the Isaac ROS container (/workspaces/isaac_ros-dev/microduck).
MODEL_DIRS = [os.environ.get("DUCK_MODELS", ""), "models",
              *(os.path.join(root, mod, "models")
                for root in (os.path.expanduser("~/microduck"), "/workspaces/isaac_ros-dev/microduck")
                for mod in ("sil", "synthetic-data"))]


def resolve_model(name):
    """'duck' -> duck_ball_person.onnx; 'randomized_lighting' or 'fixed_lighting' -> duck_ball_person_<name>.onnx.
    Looks in the first models folder that has the file; anything ending in .onnx or holding a slash is a path."""
    if name.endswith(".onnx") or os.sep in name:
        return os.path.abspath(os.path.expanduser(name))
    fn = "duck_ball_person.onnx" if name == "duck" else f"duck_ball_person_{name}.onnx"
    for d in filter(None, MODEL_DIRS):
        if os.path.exists(os.path.join(d, fn)):
            return os.path.abspath(os.path.join(d, fn))
    raise FileNotFoundError(f"{fn} not found in {MODEL_DIRS}")


def preprocess(rgb):
    """HxWx3 uint8 RGB -> [1,3,640,640] float32 0..1 (stretch, bilinear)."""
    import cv2
    x = cv2.resize(rgb, (SIZE, SIZE), interpolation=cv2.INTER_LINEAR).astype(np.float32) * (1.0 / 255.0)
    return np.ascontiguousarray(x.transpose(2, 0, 1)[None])


def decode(logits, boxes, W, H, thr):
    """Raw RT-DETR outputs -> list of (cls, score, (x1, y1, x2, y2) in image pixels).

    One label per query (the best class), like det_common.predict(); RT-DETR needs no NMS.
    """
    p = 1.0 / (1.0 + np.exp(-logits[0]))
    cls = p.argmax(-1)
    sc = p[np.arange(len(cls)), cls]
    keep = np.where(sc >= thr)[0]
    out = []
    for q in keep[np.argsort(-sc[keep])]:
        cx, cy, w, h = boxes[0][q]
        out.append((int(cls[q]), float(sc[q]),
                    ((cx - w / 2) * W, (cy - h / 2) * H, (cx + w / 2) * W, (cy + h / 2) * H)))
    return out


class _TRT:
    def __init__(self, onnx_path, engine_path):
        import tensorrt as trt
        from cuda.bindings import runtime as cudart
        self.cudart = cudart
        log = trt.Logger(trt.Logger.WARNING)
        if not os.path.exists(engine_path):
            builder = trt.Builder(log)
            net = builder.create_network(0)
            parser = trt.OnnxParser(net, log)
            with open(onnx_path, "rb") as f:
                if not parser.parse(f.read()):
                    raise RuntimeError(parser.get_error(0))
            cfg = builder.create_builder_config()
            cfg.set_flag(trt.BuilderFlag.FP16)
            prof = builder.create_optimization_profile()
            prof.set_shape("pixel_values", (1, 3, SIZE, SIZE), (1, 3, SIZE, SIZE), (1, 3, SIZE, SIZE))
            cfg.add_optimization_profile(prof)
            with open(engine_path, "wb") as f:
                f.write(builder.build_serialized_network(net, cfg))
        with open(engine_path, "rb") as f:
            self.engine = trt.Runtime(log).deserialize_cuda_engine(f.read())
        self.ctx = self.engine.create_execution_context()
        self.ctx.set_input_shape("pixel_values", (1, 3, SIZE, SIZE))
        _, self.stream = cudart.cudaStreamCreate()
        self.host, self.dev = {}, {}
        for i in range(self.engine.num_io_tensors):
            n = self.engine.get_tensor_name(i)
            shape = tuple(self.ctx.get_tensor_shape(n))
            dt = trt.nptype(self.engine.get_tensor_dtype(n))
            self.host[n] = np.empty(shape, dt)
            _, ptr = cudart.cudaMalloc(self.host[n].nbytes)
            self.dev[n] = ptr
            self.ctx.set_tensor_address(n, ptr)

    def __call__(self, x):
        c = self.cudart
        H2D, D2H = c.cudaMemcpyKind.cudaMemcpyHostToDevice, c.cudaMemcpyKind.cudaMemcpyDeviceToHost
        np.copyto(self.host["pixel_values"], x)
        c.cudaMemcpyAsync(self.dev["pixel_values"], self.host["pixel_values"].ctypes.data, x.nbytes, H2D, self.stream)
        self.ctx.execute_async_v3(self.stream)
        for n in ("logits", "pred_boxes"):
            c.cudaMemcpyAsync(self.host[n].ctypes.data, self.dev[n], self.host[n].nbytes, D2H, self.stream)
        c.cudaStreamSynchronize(self.stream)
        return self.host["logits"], self.host["pred_boxes"]


class _ORT:
    def __init__(self, onnx_path):
        import onnxruntime as ort
        prov = [p for p in ("CUDAExecutionProvider", "CPUExecutionProvider") if p in ort.get_available_providers()]
        self.s = ort.InferenceSession(onnx_path, providers=prov)

    def __call__(self, x):
        return self.s.run(["logits", "pred_boxes"], {"pixel_values": x})


class Detector:
    def __init__(self, onnx_path, backend="tensorrt", engine_path=None):
        engine_path = engine_path or os.path.splitext(onnx_path)[0] + "_fp16.plan"
        if backend == "tensorrt":
            try:
                self.run = _TRT(onnx_path, engine_path)
            except Exception as e:  # no TensorRT / no GPU: fall back, and say so
                print(f"[detector] TensorRT unavailable ({e!r}); using ONNX Runtime", flush=True)
                backend = "onnxruntime"
        if backend == "onnxruntime":
            self.run = _ORT(onnx_path)
        self.backend = backend

    def __call__(self, rgb, thr=0.5):
        """rgb: HxWx3 uint8. Returns (detections, timings_ms dict)."""
        H, W = rgb.shape[:2]
        t0 = time.perf_counter()
        x = preprocess(rgb)
        t1 = time.perf_counter()
        lo, bo = self.run(x)
        t2 = time.perf_counter()
        dets = decode(lo, bo, W, H, thr)
        t3 = time.perf_counter()
        return dets, {"pre": 1e3 * (t1 - t0), "infer": 1e3 * (t2 - t1), "post": 1e3 * (t3 - t2), "total": 1e3 * (t3 - t0)}
