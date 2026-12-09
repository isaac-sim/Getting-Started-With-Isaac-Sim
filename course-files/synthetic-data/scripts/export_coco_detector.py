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

"""Export the off-the-shelf COCO RT-DETRv2 detector to ONNX, in the same format as the course detectors.

  uv run --python 3.12 --with torch --with transformers --with onnx --with onnxruntime --with numpy --with pillow \
      python scripts/export_coco_detector.py models/rtdetr_v2_r18_coco.onnx

Downloads PekingU/rtdetr_v2_r18vd from Hugging Face (public, we don't rehost it). Input `pixel_values` [N,3,640,640]
float32 RGB in 0..1; outputs `logits` [N,300,80] and `pred_boxes` [N,300,4] (normalized cx,cy,w,h).
"""
import os
import sys

import torch
from transformers import AutoModelForObjectDetection

dst = sys.argv[1] if len(sys.argv) > 1 else "models/rtdetr_v2_r18_coco.onnx"
os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
m = AutoModelForObjectDetection.from_pretrained("PekingU/rtdetr_v2_r18vd").eval()


class Wrap(torch.nn.Module):
    def __init__(self, m):
        super().__init__()
        self.m = m

    def forward(self, pixel_values):
        o = self.m(pixel_values=pixel_values)
        return o.logits, o.pred_boxes


torch.onnx.export(Wrap(m), (torch.rand(1, 3, 640, 640),), dst, input_names=["pixel_values"],
                  output_names=["logits", "pred_boxes"],
                  dynamic_axes={"pixel_values": {0: "N"}, "logits": {0: "N"}, "pred_boxes": {0: "N"}},
                  opset_version=17, dynamo=False)
print(dst, f"{os.path.getsize(dst) / 1e6:.1f} MB")
