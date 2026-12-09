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

"""Ground-plane ray cast: a pixel on the floor -> a 3D point in the duck's base frame.

The duck has one RGB head camera and no depth sensor, so the node finds where a
detected object touches the floor by intersecting a camera ray with the plane z = 0 of
`base_footprint` (the floor under the duck, x forward, z up).

Everything here is plain numpy so the offline check and the ROS node share the same code.
"""
import numpy as np


def pixel_ray_optical(u, v, fx, fy, cx, cy):
    """Unit-free ray through pixel (u, v) in the camera optical frame (z forward, x right, y down)."""
    return np.array([(u - cx) / fx, (v - cy) / fy, 1.0])


def intersect_floor(u, v, K, R, t, plane_z=0.0, max_range=6.0):
    """Intersect the ray through pixel (u, v) with the plane z = plane_z of the base frame.

    K: (fx, fy, cx, cy). R (3x3), t (3,): pose of the camera optical frame in the base frame,
    so p_base = R @ p_cam + t. Returns the 3D point in the base frame, or None if the ray
    points at or above the horizon or lands further than max_range.
    """
    d = R @ pixel_ray_optical(u, v, *K)
    if d[2] >= -1e-6:          # parallel to the floor or pointing up: no floor hit
        return None
    s = (plane_z - t[2]) / d[2]
    p = t + s * d
    if s <= 0 or np.hypot(p[0], p[1]) > max_range:
        return None
    return p


def contact_pixel(box, cls, ball_mode="bottom"):
    """Pixel used for the ray cast.

    box = (x1, y1, x2, y2) in image pixels.
    person: bottom-center of the box (the feet on the floor).
    ball, "bottom": bottom-center of the box. Seen from above, the ball hides its own floor
      contact: the ray through the lowest silhouette pixel grazes the near side of the ball
      and lands on the floor slightly in front of the contact point, so the range comes out
      a little short (offline check, 0.5-1 m: median -4 mm with detector boxes).
      estimate_ball() casts the box center onto the plane z = r instead, which also copes
      with a ball cut off at the bottom of the frame.
    """
    x1, y1, x2, y2 = box
    return 0.5 * (x1 + x2), y2


def estimate_ball(box, K, R, t, radius, img_h=None, edge_px=2):
    """Ball floor-contact point from its box, for a known radius.

    Cast the ray through the box center and intersect it with the plane z = radius (the
    height of the ball's center), then drop the point to the floor. Needs only the ball size.

    Close to the duck the ball slides off the bottom of the frame and its box is cut off, so
    the box center moves up and the range comes out long. If the box touches the bottom edge
    (img_h given), use the top edge instead: the ray through the top of the ball meets the
    plane z = 2 * radius near the ball's top.
    """
    x1, y1, x2, y2 = box
    if img_h is not None and y2 >= img_h - 1 - edge_px and y1 > edge_px:
        c = intersect_floor(0.5 * (x1 + x2), y1, K, R, t, plane_z=2 * radius)
    else:
        c = intersect_floor(0.5 * (x1 + x2), 0.5 * (y1 + y2), K, R, t, plane_z=radius)
    if c is None:
        return None
    return np.array([c[0], c[1], 0.0])


def push_along_ray(p, t, offset):
    """Move a floor point `offset` meters further from the camera, horizontally.

    The bottom of a person's box is the toe of the nearer shoe, which lies in front of the
    point between the feet; the offline check measured about 0.11 m on Isaac Sim's characters.
    """
    d = np.array([p[0] - t[0], p[1] - t[1]])
    n = np.hypot(*d)
    if n < 1e-6 or offset == 0.0:
        return p
    return np.array([p[0] + offset * d[0] / n, p[1] + offset * d[1] / n, p[2]])


def estimate_floor_point(box, K, R, t):
    """Floor point under the bottom-center of the box (person feet; ball 'bottom' mode)."""
    u, v = contact_pixel(box, None)
    return intersect_floor(u, v, K, R, t, plane_z=0.0)


def quat_to_R(x, y, z, w):
    n = np.sqrt(x * x + y * y + z * z + w * w)
    x, y, z, w = x / n, y / n, z / n, w / n
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])
