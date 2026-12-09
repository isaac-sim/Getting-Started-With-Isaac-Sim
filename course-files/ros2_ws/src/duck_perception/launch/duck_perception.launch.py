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

"""Perception for the duck demo: one node, detector + ground-plane ray cast.

Same output topics as SIL's duck_ground_truth.launch.py (/ball_estimate, /person_estimate,
PointStamped in base_footprint), so the demo swaps estimators with one launch argument.

  ros2 launch duck_perception duck_perception.launch.py [backend:=tensorrt|onnxruntime] [model:=duck|randomized_lighting|fixed_lighting|/path/to/x.onnx]
                                          [camera_height_offset:=0.0] [ball_radius:=0.06]
                                          [score_threshold:=0.5] [ball_mode:=centre|bottom] [use_sim_time:=true]

Run inside isaac_ros_dev_container, in the shell where you built the workspace with the venv active
(onnxruntime + opencv-python-headless, plus cuda-python for TensorRT).
"""
import yaml
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration as LC
from launch_ros.actions import Node

ARGS = {
    "model": "duck",
    "backend": "onnxruntime",
    "score_threshold": "0.5",
    "ball_radius": "0.06",
    "ball_mode": "centre",
    "person_offset": "0.11",
    "camera_height_offset": "0.0",
    "use_sim_time": "true",
}


def nodes(context):
    params = {k: yaml.safe_load(LC(k).perform(context)) for k in ARGS}
    return [Node(package="duck_perception", executable="perception_node", name="perception", output="screen",
                 parameters=[params])]


def generate_launch_description():
    return LaunchDescription([DeclareLaunchArgument(k, default_value=v) for k, v in ARGS.items()]
                             + [OpaqueFunction(function=nodes)])
