#!/usr/bin/env python3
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

"""frame_done: test-harness relay for perception:=detector. /detections (one per processed frame) -> std_msgs/Header
on /perception/frame_done, so sim_demo.py can hold the sim until the CPU detector has finished each frame (the sim
runs faster than real time; without this the detector would see ~2 frames per sim second instead of 10).
A Header is small and its type is identical in Isaac Sim's bundled rclpy and the container's Jazzy."""
import sys

import rclpy
import rclpy.executors
from std_msgs.msg import Header
from vision_msgs.msg import Detection2DArray


def main():
    rclpy.init(args=sys.argv)
    n = rclpy.create_node("frame_done")
    pub = n.create_publisher(Header, "/perception/frame_done", 10)
    n.declare_parameter("stamp_shift", 0.0)   # perception's stamp_shift: its output stamps are the image stamp minus this
    shift = int(round(float(n.get_parameter("stamp_shift").value) * 1e9))

    def done(m):
        h = m.header
        if shift:
            ns = h.stamp.sec * 1_000_000_000 + h.stamp.nanosec + shift
            h.stamp.sec, h.stamp.nanosec = ns // 1_000_000_000, ns % 1_000_000_000
        pub.publish(h)
    n.create_subscription(Detection2DArray, "/detections", done, 10)
    try:
        rclpy.spin(n)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        n.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
