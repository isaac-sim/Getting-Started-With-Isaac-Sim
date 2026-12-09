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

"""Build the duck's IMU publisher graph: /Graph/ROS_Imu.

Run once in Isaac Sim's Script Editor (Window > Script Editor) with sil-02-start.usda open, then press Play.
On Playback Tick -> Isaac Read IMU (the trunk IMU, gravity included) -> ROS2 Publish Imu on /imu,
frame trunk_base, stamped with simulation time.
"""
import omni.graph.core as og

IMU_PRIM = "/World/Duck/Geometry/trunk_base/imu/Imu"
keys = og.Controller.Keys
og.Controller.edit({"graph_path": "/Graph/ROS_Imu", "evaluator_name": "execution"}, {
    keys.CREATE_NODES: [
        ("Tick", "omni.graph.action.OnPlaybackTick"),
        ("Ctx", "isaacsim.ros2.bridge.ROS2Context"),
        ("Time", "isaacsim.core.nodes.IsaacReadSimulationTime"),
        ("Read", "isaacsim.sensors.physics.IsaacReadIMU"),
        ("Pub", "isaacsim.ros2.bridge.ROS2PublishImu"),
    ],
    keys.SET_VALUES: [
        ("Read.inputs:imuPrim", IMU_PRIM),
        ("Read.inputs:readGravity", True),
        ("Pub.inputs:topicName", "imu"),
        ("Pub.inputs:frameId", "trunk_base"),
    ],
    keys.CONNECT: [
        ("Tick.outputs:tick", "Read.inputs:execIn"),
        ("Read.outputs:execOut", "Pub.inputs:execIn"),
        ("Ctx.outputs:context", "Pub.inputs:context"),
        ("Time.outputs:simulationTime", "Pub.inputs:timeStamp"),
        ("Read.outputs:linAcc", "Pub.inputs:linearAcceleration"),
        ("Read.outputs:angVel", "Pub.inputs:angularVelocity"),
        ("Read.outputs:orientation", "Pub.inputs:orientation"),
    ],
})
print("Built /Graph/ROS_Imu: /imu, frame trunk_base")
