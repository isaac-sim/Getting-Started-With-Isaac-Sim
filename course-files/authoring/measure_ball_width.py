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

"""Measure how wide the ball looks in the head camera (Authoring 02, Check the Camera Against the Spec).

Open this file in Window > Script Editor (File > Open) with the playroom open, and click Run. It renders the
head camera once and prints the ball's bounding box width in pixels, using the ball's existing `class: ball`
label. Move the ball (X 1.08, then X 2.08) and run it again. It doesn't save anything.
"""
import asyncio

import omni.replicator.core as rep

# ---- Settings --------------------------------------------------------------------------------------------
CAM = "/World/Duck/Geometry/trunk_base/neck/neck_pitch/yaw_roll_motion/jaw_soft/head_camera/Camera"
RESOLUTION = (1280, 720)  # width, height in pixels
# ----------------------------------------------------------------------------------------------------------


async def measure():
    rp = rep.create.render_product(CAM, RESOLUTION)
    bb = rep.AnnotatorRegistry.get_annotator("bounding_box_2d_tight")
    bb.attach([rp])
    await rep.orchestrator.step_async(rt_subframes=16)
    data = bb.get_data()
    for box in data["data"]:
        if data["info"]["idToLabels"][str(box["semanticId"])].get("class") == "ball":
            print("ball", box["x_max"] - box["x_min"] + 1, "px wide")
    bb.detach([rp])
    rp.destroy()


asyncio.ensure_future(measure())
