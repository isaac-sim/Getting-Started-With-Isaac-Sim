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

# Camera and IMUs: print what the duck's two IMUs read.
# Press Play first, then open this in Window > Script Editor (File > Open) and press Run (Ctrl+Enter).
# It waits half a second of simulation, then prints each IMU's linear acceleration in m/s^2,
# in the IMU's own axes. At rest an accelerometer reads +9.81 along the axis that points up.
import omni.kit.app
import omni.timeline
import omni.usd
from isaacsim.core.experimental.utils.app import enable_extension
from pxr import Usd

DUCK = "/World/Duck"

enable_extension("isaacsim.sensors.experimental.physics")
from isaacsim.sensors.experimental.physics import IMUSensor  # noqa: E402

stage = omni.usd.get_context().get_stage()
paths = {}
for prim in Usd.PrimRange(stage.GetPrimAtPath(DUCK)):
    if prim.GetTypeName() == "IsaacImuSensor":
        paths[prim.GetParent().GetName()] = prim.GetPath().pathString  # "imu" (trunk) or "head_imu"
if not paths:
    raise RuntimeError(f"No IsaacImuSensor prims under {DUCK}. Add the IMUs first.")
if not omni.timeline.get_timeline_interface().is_playing():
    raise RuntimeError("Press Play first: an IMU only reads while the simulation runs.")
sensors = {name: IMUSensor(path) for name, path in paths.items()}


async def read_after(seconds=0.5):
    timeline = omni.timeline.get_timeline_interface()
    t_end = timeline.get_current_time() + seconds
    while timeline.get_current_time() < t_end:
        await omni.kit.app.get_app().next_update_async()
    for name, sensor in sorted(sensors.items()):
        x, y, z = sensor.get_data()["linear_acceleration"]
        print(f"{name:9s} x {x:6.2f}  y {y:6.2f}  z {z:6.2f}  m/s^2")


import asyncio  # noqa: E402

asyncio.ensure_future(read_after())
