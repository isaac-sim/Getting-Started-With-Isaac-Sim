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

"""Print what a walking policy file expects: input and output sizes, and the names stored in its metadata.

    python inspect_policy.py duck_walk.onnx

Needs only onnxruntime (installed in the Isaac ROS venv in Before You Start).
"""
import sys

import onnxruntime as ort

path = sys.argv[1] if len(sys.argv) > 1 else "duck_walk.onnx"
sess = ort.InferenceSession(path, providers=["CPUExecutionProvider"])
meta = sess.get_modelmeta().custom_metadata_map

print(f"policy file: {path}")
for i in sess.get_inputs():
    print(f"input   {i.name:8s} {i.shape}  -> {i.shape[-1]} inputs")
for o in sess.get_outputs():
    print(f"output  {o.name:8s} {o.shape}  -> {o.shape[-1]} outputs")

print("observation groups:", meta.get("observation_names", "(not stored)").replace(",", ", "))
print("command groups:    ", meta.get("command_names", "(not stored)").replace(",", ", "))
if "vel_delay_steps" in meta:
    print("joint velocity delay (steps):", meta["vel_delay_steps"])

names = meta.get("joint_names", "").split(",") if meta.get("joint_names") else []
default = meta.get("default_joint_pos", "").split(",") if meta.get("default_joint_pos") else []
print(f"joint names in policy order ({len(names)}):")
for k, n in enumerate(names):
    d = f"  default {float(default[k]):+.3f} rad" if k < len(default) else ""
    print(f"  {k:2d} {n:16s}{d}")
