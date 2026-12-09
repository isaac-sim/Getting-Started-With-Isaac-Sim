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

"""perception: head-camera image -> detector -> ground-plane ray cast -> /ball_estimate, /person_estimate.

One node, as in the 3-node demo layout (perception, ball_game, policy_runner).

Quick start (Isaac ROS container; the workspace is built and sourced, see course-files/ros2_ws/README.md):
  ros2 launch duck_perception duck_perception.launch.py backend:=onnxruntime            # the duck's detector
  ros2 launch duck_perception duck_perception.launch.py backend:=onnxruntime model:=fixed_lighting    # the fixed-lighting detector (or randomized_lighting, or a path)
  ros2 launch duck_perception duck_perception.launch.py camera_height_offset:=0.05       # "the camera is 5 cm higher"
  ros2 launch duck_perception duck_perception.launch.py camera_pitch_offset_deg:=4       # "the camera is tilted 4 deg further down"
  ros2 run duck_perception perception_node --ros-args -p model:=duck                     # the node alone

README (short)
  Files     duck_perception/perception_node.py  this node (ROS in/out, locate())
            duck_perception/detector.py         RT-DETR pre/post-processing, TensorRT or ONNX Runtime
            duck_perception/geometry.py         the ground-plane ray cast, plain numpy
            duck_perception/person_range.py     the clipped-person anchor rule (person_clip:=anchor)
            tools/offline_check.py              range error vs ground truth on rendered frames (no ROS)
            tools/frame_replay.py               fake head camera from rendered frames (tests the ROS wiring)
            solutions/person_clipped.py         reference solution, lesson 07 challenge
  Models    `model` is a path, or a short name duck | randomized_lighting | fixed_lighting that resolves to duck_ball_person[_<name>].onnx in
            the first existing folder of: $DUCK_MODELS, ./models, ~/microduck/sil/models,
            ~/microduck/synthetic-data/models (and the same two under /workspaces/isaac_ros-dev/microduck).
  Backends  tensorrt (builds <model>_fp16.plan on first start, ~1 min; needs cuda-python in the venv)
            or onnxruntime (CPU, or GPU if onnxruntime-gpu is installed).

Subscribes
  /duck/head_camera/image_raw    sensor_msgs/Image (rgb8)
  /duck/head_camera/camera_info  sensor_msgs/CameraInfo (intrinsics; any resolution)
  /tf                            base_footprint -> head_camera_optical (looked up at the image stamp)
Publishes
  /ball_estimate, /person_estimate  geometry_msgs/PointStamped in base_footprint, stamped with the image
                                    stamp. Only when the object is detected: no message for > 0.5 s
                                    means "lost" to the behavior node. z = 0, except a person box cut
                                    by the bottom edge with person_clip:=anchor: z = the estimate's
                                    along-ray 1-sigma (m), which person_tracker passes to the filter.
  /detections                       vision_msgs/Detection2DArray (class_id "ball" / "person")
  /perception/image_annotated       sensor_msgs/Image rgb8, boxes + range (only if someone subscribes)

Position: the real Microduck has no depth camera, so positions come from the RGB box
and the camera pose: a ray through the box is intersected with the floor (geometry.py).
  ball   ray through the box center onto the plane z = ball_radius, dropped to the floor
         (ball_mode:=centre, default) or bottom-center onto z = 0 (ball_mode:=bottom)
  person ray through the box bottom-center onto z = 0 (the feet)
  person, box cut by the bottom edge (feet below the frame), person_clip:=
         none    as above (reads long)
         width   range = person_width * fx / box width, capped at the bottom-row ray cast
         anchor  the width range, capped at the distance to the median of the last whole-box floor points
                 (person_range.py, the default for following). Params, anchor only: fixed_frame (odom, the frame the
                 points are kept in), clip_margin (0.05 m, subtracted), clip_max_age (6 s, older points ignored)
"""
import json
import os
import sys
import time

import numpy as np
import rclpy
import rclpy.executors
from geometry_msgs.msg import PointStamped
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from rclpy.time import Time
from sensor_msgs.msg import CameraInfo, Image
from tf2_ros import Buffer, TransformListener
from vision_msgs.msg import Detection2D, Detection2DArray, ObjectHypothesisWithPose

from duck_perception.detector import CLASSES, Detector, resolve_model
from duck_perception.geometry import estimate_ball, estimate_floor_point, push_along_ray, quat_to_R
from duck_perception.person_range import ClippedPersonRange



class Perception(Node):
    def __init__(self):
        super().__init__("perception")
        P = self.declare_parameter
        P("model", "duck")                        # path, or duck | randomized_lighting | fixed_lighting (see resolve_model)
        P("backend", "onnxruntime")               # onnxruntime | tensorrt
        P("score_threshold", 0.5)                 # detector/report.md operating point
        P("base_frame", "base_footprint")
        P("ball_radius", 0.06)                    # m; main ball is 120 mm
        P("ball_mode", "centre")                  # centre | bottom
        P("person_offset", 0.11)                  # m: box-bottom toe -> point between the feet (offline check)
        P("max_range", 6.0)
        P("tf_timeout", 0.1)
        P("camera_height_offset", 0.0)            # m added to the camera height from TF
        P("camera_pitch_offset_deg", 0.0)         # deg: pretend the camera is pitched further down than TF says (a wrong mount value)
        P("person_clip", "none")                  # none | width | anchor: person box cut by the bottom edge (see locate)
        P("person_width", 0.40)                   # m, width rule
        P("fixed_frame", "odom")                  # person_clip:=anchor: frame the whole-box anchors are kept in
        P("clip_margin", 0.05)                    # m, anchor rule (person_range.py)
        P("clip_max_age", 6.0)                    # s, anchor rule
        P("ball_size_tol", 0.5)                   # ball box must be within +-50 % of the ball's size at its range (0 = off)
        P("stamp_shift", 0.0)                     # s: the image shows the scene this long before its stamp (sim: ~0.04): pose lookups and output stamps use stamp - shift
        P("cut_min_hw", 0.0)                      # a ball box cut by a frame edge is used only if its h/w >= this (0 = always); cut boxes give the range a wrong size
        P("ball_score", 0.0)                      # ball estimates need at least this score (a distractor ball scores 0.5-0.8, the ball 0.9+); 0 = score_threshold
        P("log_thr", 0.15)                        # box_log also keeps detections down to this score ("low")
        P("pose_log", False)                      # box_log: also the camera pose at stamp-80 ms .. +40 ms (timing check)
        P("box_log", "")                          # path: if set, one JSON line per frame (stamp, boxes, estimates)
        g = lambda n: self.get_parameter(n).value  # noqa: E731
        self.thr, self.base = g("score_threshold"), g("base_frame")
        self.radius, self.ball_mode, self.max_range = g("ball_radius"), g("ball_mode"), g("max_range")
        self.person_offset = g("person_offset")
        self.tf_timeout = Duration(seconds=g("tf_timeout"))
        self.height_offset = float(g("camera_height_offset"))
        a = np.radians(float(g("camera_pitch_offset_deg")))   # rotation about the optical x axis (z forward, y down)
        self.pitch_R = np.array([[1, 0, 0], [0, np.cos(a), np.sin(a)], [0, -np.sin(a), np.cos(a)]])
        self.person_clip, self.person_width = str(g("person_clip")), float(g("person_width"))
        self.size_tol = float(g("ball_size_tol"))
        self.log_thr = float(g("log_thr"))
        self.shift_ns = int(round(float(g("stamp_shift")) * 1e9))
        self.cut_hw = float(g("cut_min_hw"))
        self.ball_score = float(g("ball_score"))
        self.pose_log = bool(g("pose_log"))
        self.box_log = open(g("box_log"), "w") if g("box_log") else None
        self.fixed = g("fixed_frame")
        self.clip = ClippedPersonRange(margin=float(g("clip_margin")), max_age=float(g("clip_max_age")))
        self.sd = {}                              # name -> along-ray sd published in point.z for this frame

        model = resolve_model(g("model"))
        self.det = Detector(model, g("backend"))
        self.get_logger().info(f"detector {os.path.basename(model)} on {self.det.backend}")

        self.tf = Buffer()
        self.tfl = TransformListener(self.tf, self)
        self.K = None
        self.create_subscription(CameraInfo, "/duck/head_camera/camera_info", self.on_info, qos_profile_sensor_data)
        self.create_subscription(Image, "/duck/head_camera/image_raw", self.on_image, qos_profile_sensor_data)
        self.pub = {"ball": self.create_publisher(PointStamped, "/ball_estimate", 10),
                    "person": self.create_publisher(PointStamped, "/person_estimate", 10)}
        self.pub_det = self.create_publisher(Detection2DArray, "/detections", 10)
        self.pub_img = self.create_publisher(Image, "/perception/image_annotated", 2)
        self.stats = {"frames": 0, "tf_fallback": 0, "no_tf": 0, "ms": []}
        self.create_timer(10.0, self.report)

    def on_info(self, m):
        self.K = (m.k[0], m.k[4], m.k[2], m.k[5])

    def camera_pose(self, frame, stamp):
        """R, t of the camera optical frame in the base frame at the image stamp (latest as fallback)."""
        try:
            tr = self.tf.lookup_transform(self.base, frame, Time.from_msg(stamp), self.tf_timeout)
        except Exception:
            try:
                tr = self.tf.lookup_transform(self.base, frame, Time())
                self.stats["tf_fallback"] += 1
            except Exception:
                self.stats["no_tf"] += 1
                return None
        q, p = tr.transform.rotation, tr.transform.translation
        # camera_height_offset: pretend the camera sits higher (or lower) than TF says
        # camera_pitch_offset_deg: pretend the camera is tilted down by that much more than TF says
        return quat_to_R(q.x, q.y, q.z, q.w) @ self.pitch_R, np.array([p.x, p.y, p.z + self.height_offset])

    def base_in_fixed(self, stamp):
        """(x, y, cos yaw, sin yaw) of the base in fixed_frame at stamp, or None (no anchor rule this frame)."""
        try:
            tr = self.tf.lookup_transform(self.fixed, self.base, Time.from_msg(stamp), self.tf_timeout)
        except Exception:
            return None
        q, p = tr.transform.rotation, tr.transform.translation
        yaw = np.arctan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        return p.x, p.y, float(np.cos(yaw)), float(np.sin(yaw))

    def locate(self, name, box, R, t, img_h):
        """Box -> floor point in the base frame (ground-plane ray cast, no depth).

        This is the one function to change if the position method changes; topics stay the same.
        """
        if name == "ball" and self.ball_mode == "centre":
            return estimate_ball(box, self.K, R, t, self.radius, img_h=img_h)
        if name == "person" and self.person_clip in ("width", "anchor") and box[3] >= img_h - 3:
            p = self.clipped_person(box, R, t, img_h)
            return self.anchored(p) if self.person_clip == "anchor" else p
        p = estimate_floor_point(box, self.K, R, t)
        if p is not None and name == "person":
            p = push_along_ray(p, t, self.person_offset)
            if self.person_clip == "anchor" and self.odom_pose is not None:
                self.clip.whole(self.stamp_s, self.to_fixed(p))
        return p

    def to_fixed(self, p):
        x0, y0, c, s = self.odom_pose
        return x0 + c * p[0] - s * p[1], y0 + s * p[0] + c * p[1]

    def anchored(self, p):
        """person_clip:=anchor (following): the width rule's point, pulled in to no farther than the recent
        whole-box floor points (person_range.py). Sets self.sd["person"], published as point.z."""
        if p is None or self.odom_pose is None:
            self.sd["person"] = self.clip.sd_width
            return p
        rng = float(np.hypot(p[0], p[1]))
        new, sd, _ = self.clip.clipped(self.stamp_s, rng, self.odom_pose[:2])
        self.sd["person"] = sd
        k = new / max(rng, 1e-6)
        return np.array([p[0] * k, p[1] * k, 0.0])

    def clipped_person(self, box, R, t, img_h):
        """person_clip:=width (following): the feet
        are below the frame, so the box bottom is the image edge and the ray cast reads long. Use range ~ person_width
        * fx / box width along the box's center column, clamped to where the bottom row meets the floor (the feet are
        out of frame, so the person is nearer than that). A box also cut at a side still gives an upper bound (the
        visible width is less than the person's), and close up (< 0.5 m, box near frame-wide) it is the tighter one:
        the edge bound alone read 2-3x long there."""
        x1, y1, x2, y2 = box
        edge = estimate_floor_point((x1, y1, x2, img_h - 1), self.K, R, t)
        if edge is None:
            return edge
        d = np.array([edge[0] - t[0], edge[1] - t[1]])
        edge_rng = np.hypot(*d)
        rng = min(self.person_width * self.K[0] / max(x2 - x1, 1.0), edge_rng)
        return np.array([t[0] + d[0] / edge_rng * rng, t[1] + d[1] / edge_rng * rng, 0.0])

    def on_image(self, msg):
        if self.K is None:
            return
        t0 = time.perf_counter()
        rgb = np.frombuffer(msg.data, np.uint8).reshape(msg.height, msg.step)[:, :msg.width * 3].reshape(msg.height, msg.width, 3)
        if msg.encoding == "bgr8":
            rgb = rgb[..., ::-1]
        if self.shift_ns:
            ns = msg.header.stamp.sec * 1_000_000_000 + msg.header.stamp.nanosec - self.shift_ns
            msg.header.stamp.sec, msg.header.stamp.nanosec = ns // 1_000_000_000, ns % 1_000_000_000
        dets, _ = self.det(rgb, min(self.thr, self.log_thr) if self.box_log else self.thr)
        low = [d for d in dets if d[1] < self.thr]
        dets = [d for d in dets if d[1] >= self.thr]
        pose = self.camera_pose(msg.header.frame_id, msg.header.stamp)
        self.stamp_s = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
        self.odom_pose, self.sd = (self.base_in_fixed(msg.header.stamp) if self.person_clip == "anchor" else None), {}

        arr = Detection2DArray(header=msg.header)
        best = {}
        for c, s, b in dets:
            d = Detection2D(header=msg.header)
            d.bbox.center.position.x, d.bbox.center.position.y = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            d.bbox.size_x, d.bbox.size_y = b[2] - b[0], b[3] - b[1]
            h = ObjectHypothesisWithPose()
            h.hypothesis.class_id, h.hypothesis.score = CLASSES[c], s
            d.results.append(h)
            arr.detections.append(d)
            if CLASSES[c] == "ball" and pose is not None and not self.ball_size_ok(b, pose, msg.width, msg.height):
                continue
            if CLASSES[c] == "ball" and s < self.ball_score:
                continue
            if CLASSES[c] == "ball" and self.cut_hw > 0 and (b[0] <= 2 or b[2] >= msg.width - 3 or b[1] <= 2 or b[3] >= msg.height - 3) \
                    and (b[3] - b[1]) < self.cut_hw * (b[2] - b[0]):
                continue
            best.setdefault(CLASSES[c], b)        # dets are sorted by score: first = best
        self.pub_det.publish(arr)

        pts = {}
        if pose is not None:
            R, t = pose
            for name, b in best.items():
                p = self.locate(name, b, R, t, msg.height)
                if p is None or np.hypot(p[0], p[1]) > self.max_range:
                    continue
                out = PointStamped()
                out.header.stamp, out.header.frame_id = msg.header.stamp, self.base
                out.point.x, out.point.y, out.point.z = float(p[0]), float(p[1]), float(self.sd.get(name, 0.0))
                self.pub[name].publish(out)
                pts[name] = p
        poses = {}
        if self.box_log and self.pose_log:
            for k in range(-4, 3):
                try:
                    tr = self.tf.lookup_transform(self.base, msg.header.frame_id, Time(nanoseconds=int(self.stamp_s * 1e9) + k * 20_000_000), self.tf_timeout)
                    q, p0 = tr.transform.rotation, tr.transform.translation
                    poses[k] = [round(float(v), 5) for v in (p0.x, p0.y, p0.z, q.x, q.y, q.z, q.w)]
                    tb = self.tf.lookup_transform("odom", self.base, Time(nanoseconds=int(self.stamp_s * 1e9) + k * 20_000_000), self.tf_timeout)
                    q, p0 = tb.transform.rotation, tb.transform.translation
                    poses[k] += [round(float(v), 5) for v in (p0.x, p0.y, q.z, q.w)]
                except Exception:
                    pass
        if self.box_log:
            st = msg.header.stamp
            self.box_log.write(json.dumps({"t": round(st.sec + st.nanosec * 1e-9, 3),
                                           "now": round(self.get_clock().now().nanoseconds * 1e-9, 3),
                                           "ms": round(1e3 * (time.perf_counter() - t0), 1),
                                           **({"poses": poses} if poses else {}),
                                           "low": [[CLASSES[c], round(float(s), 3), [round(float(v), 1) for v in b]] for c, s, b in low[:4]],
                                           "dets": [[CLASSES[c], round(float(s), 3), [round(float(v), 1) for v in b]] for c, s, b in dets],
                                           "est": {k: [round(float(v), 3) for v in p[:2]] for k, p in pts.items()},
                                           **({"sd": {k: round(v, 3) for k, v in self.sd.items()}} if self.sd else {})}) + "\n")
            if self.stats["frames"] % 20 == 0:
                self.box_log.flush()
        self.stats["frames"] += 1
        self.stats["ms"].append(1e3 * (time.perf_counter() - t0))
        if self.pub_img.get_subscription_count():
            self.publish_annotated(msg, rgb, dets, pts)

    def ball_size_ok(self, box, pose, img_w, img_h):
        """A ball box whose size, at the range its position implies, is not a 120 mm ball (a marble, a distant toy) is
        not the ball. Boxes cut by the frame edge are kept: their size is not the ball's."""
        x1, y1, x2, y2 = box
        if self.size_tol <= 0 or x1 <= 2 or x2 >= img_w - 3 or y1 <= 2 or y2 >= img_h - 3:
            return True
        R, t = pose
        p = estimate_ball(box, self.K, R, t, self.radius, img_h=img_h)
        if p is None:
            return True
        dist = float(np.sqrt((p[0] - t[0]) ** 2 + (p[1] - t[1]) ** 2 + (t[2] - self.radius) ** 2))
        diam = 0.5 * ((x2 - x1) + (y2 - y1)) * dist / float(self.K[0])
        return abs(diam / (2 * self.radius) - 1.0) <= self.size_tol

    def publish_annotated(self, msg, rgb, dets, pts):
        import cv2
        im = np.ascontiguousarray(rgb.copy())
        col = {0: (255, 140, 0), 1: (0, 200, 255)}
        for c, s, b in dets:
            x1, y1, x2, y2 = (int(round(v)) for v in b)
            cv2.rectangle(im, (x1, y1), (x2, y2), col[c], 2)
            txt = f"{CLASSES[c]} {s:.2f}"
            cv2.putText(im, txt, (x1, max(12, y1 - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, col[c], 1, cv2.LINE_AA)
        y = 18
        for name, p in pts.items():
            cv2.putText(im, f"{name}: x {p[0]:.2f} y {p[1]:+.2f} m  ({np.hypot(p[0], p[1]):.2f} m)",
                        (8, y), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
            y += 18
        out = Image(header=msg.header, height=im.shape[0], width=im.shape[1], encoding="rgb8",
                    is_bigendian=0, step=im.shape[1] * 3, data=im.tobytes())
        self.pub_img.publish(out)

    def report(self):
        ms = self.stats["ms"]
        if ms:
            self.get_logger().info(
                f"{self.stats['frames']} frames, callback p50 {np.percentile(ms, 50):.1f} ms p99 {np.percentile(ms, 99):.1f} ms, "
                f"tf fallback {self.stats['tf_fallback']}, no tf {self.stats['no_tf']}")
            self.stats["ms"] = []


def main():
    rclpy.init(args=sys.argv)
    n = Perception()
    try:
        rclpy.spin(n)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        n.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
