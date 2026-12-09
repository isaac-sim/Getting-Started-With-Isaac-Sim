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

"""Close-range person range when the feet are below the frame (following a person). Plain numpy, no ROS.

Up close the person's feet leave the bottom of the head camera frame (box bottom = image bottom). The ray cast
through the box bottom then lands behind the person, and the width rule (perception_node.clipped_person) reads
long too: a box cut at the hips is narrower than the shoulders, about 0.2 m "wide" at 0.3-0.5 m against the
0.40 m the rule assumes. In detector runs at a true range of 0.3-0.5 m the published range read 0.17-0.37 m long
(median), and the follower closed in to contact.

What survives the cut: where the feet were. While the feet were in frame the box-bottom ray cast is good (median
+0.07 m, mostly the toe offset), so the node keeps the last few whole-box floor points in a fixed frame (odom).
For a cut box the range is no more than the distance from the duck now to the median of those points, less
`margin`: the person came toward the duck, or the duck walked in; either way they are not farther than when last
seen whole. Then
    range = min(width-rule range, anchor range - margin)        (anchor only if one is <= max_age s old)
It reads short when the person has walked away since (feet back in frame within ~1 m, so the anchor refreshes),
never long because of the cut: the follower stops or holds a little early instead of walking in.
Uncertainty: a cut box gets sd_along (m, 1-sigma along the camera ray), larger than the tracker's range model.
"""
import math

import numpy as np


class ClippedPersonRange:
    def __init__(self, n_anchor=5, max_age=6.0, margin=0.05, sd_anchor=0.15, sd_width=0.3):
        self.n, self.max_age, self.margin = int(n_anchor), float(max_age), float(margin)
        self.sd_anchor, self.sd_width = float(sd_anchor), float(sd_width)
        self.anchors = []                 # (t, x, y) whole-box person floor points in the fixed frame

    def whole(self, t, p_fixed):
        """A person box with the feet in frame: its floor point (fixed frame, x y) becomes an anchor."""
        self.anchors = (self.anchors + [(float(t), float(p_fixed[0]), float(p_fixed[1]))])[-self.n:]

    def anchor_range(self, t, origin_fixed):
        """Distance from origin (fixed frame) to the median of the recent anchors, or None (none fresh). No bearing
        check: the person moves sideways as they come in, and a bearing gate dropped the anchor in exactly the
        0.4-0.5 m frames it is for."""
        a = [q for q in self.anchors if 0.0 <= t - q[0] <= self.max_age]
        if not a:
            return None
        mx, my = np.median(np.array([q[1:] for q in a]), axis=0)
        return math.hypot(mx - origin_fixed[0], my - origin_fixed[1])

    def clipped(self, t, rng, origin_fixed):
        """Range for a cut box: rng (the width rule's) capped by the anchor. -> (range, sd_along, used_anchor)."""
        ra = self.anchor_range(t, origin_fixed)
        if ra is None:
            return rng, self.sd_width, False
        return max(0.05, min(rng, ra - self.margin)), self.sd_anchor, True
