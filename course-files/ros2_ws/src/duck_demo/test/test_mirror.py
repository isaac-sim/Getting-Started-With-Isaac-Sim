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

"""Offline tests for microduck_runner's left-right mirror (the left kick is the right kick mirrored).

    python3 -m pytest -q test_mirror.py        (host: `uv run --with pytest --with numpy python -m pytest -q test_mirror.py`)

ROS and onnxruntime are stubbed, so only numpy is needed.
"""
import sys
import types

import numpy as np

for name in ("onnxruntime", "rclpy", "rclpy.node", "rclpy.qos", "geometry_msgs", "geometry_msgs.msg", "sensor_msgs",
             "sensor_msgs.msg", "std_msgs", "std_msgs.msg"):
    sys.modules.setdefault(name, types.ModuleType(name))
sys.modules["rclpy.node"].Node = object
for attr in ("QoSProfile", "ReliabilityPolicy", "HistoryPolicy"):
    setattr(sys.modules["rclpy.qos"], attr, object)
sys.modules["geometry_msgs.msg"].Twist = object
sys.modules["sensor_msgs.msg"].Imu = sys.modules["sensor_msgs.msg"].JointState = object
sys.modules["std_msgs.msg"].String = object

from duck_demo.microduck_runner import DEFAULT_POS, POLICY_JOINTS, mirror_joints, mirror_obs  # noqa: E402


def test_home_pose_is_symmetric():
    assert np.allclose(mirror_joints(DEFAULT_POS), DEFAULT_POS, atol=1e-6)


def test_mirror_swaps_legs():
    v = np.zeros(14, np.float32)
    v[POLICY_JOINTS.index("right_knee")] = 0.5
    m = mirror_joints(v)
    assert m[POLICY_JOINTS.index("left_knee")] == -0.5
    assert np.count_nonzero(m) == 1


def test_mirror_twice_is_identity():
    rng = np.random.default_rng(0)
    obs = rng.standard_normal(61).astype(np.float32)
    assert np.allclose(mirror_obs(mirror_obs(obs)), obs)
    assert np.allclose(mirror_joints(mirror_joints(obs[:14])), obs[:14])


def test_mirror_obs_flips_lateral_terms():
    obs = np.zeros(61, np.float32)
    obs[0:3] = [0.1, 0.2, 0.3]     # gyro roll, pitch, yaw
    obs[3:6] = [0.0, 0.1, -1.0]    # gravity
    obs[48:51] = [0.3, 0.1, 0.2]   # cmd vx, vy, wz
    m = mirror_obs(obs)
    assert np.allclose(m[0:3], [-0.1, 0.2, -0.3])
    assert np.allclose(m[3:6], [0.0, -0.1, -1.0])
    assert np.allclose(m[48:51], [0.3, -0.1, -0.2])
