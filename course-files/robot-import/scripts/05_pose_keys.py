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

# Poses on a Stand: switch the Microduck's pose from the keyboard.
# Open in Window > Script Editor (File > Open) and press Run (Ctrl+Enter). Run it again any time; it replaces itself.
#
#   1  stand      the default pose the walking policy starts from
#   2  sit        hips and knees folded 70 degrees, legs up in front
#   3  look up    head_pitch target 0 instead of 20: the head tilts 20 degrees up
#   0  report     print each joint's target and actual angle (during Play)
#
# Keys 4 and 5 are free: add your own poses to POSES with those keys.
# Each key writes drive target positions (in degrees) on the duck's joints. Running the script
# also sets the stand pose straight away, so the targets are saved with your scene.
# Click in the viewport before pressing a key. The keys work with or without Play.
import builtins

import carb.input
import omni.appwindow
import omni.usd
from pxr import Usd, UsdPhysics

DUCK = "/World/Duck"

STAND = {
    "left_hip_yaw": 0.0, "left_hip_roll": -5.0, "left_hip_pitch": -26.24, "left_knee": -0.28, "left_ankle": 25.95,
    "neck_pitch": 20.0, "head_pitch": 20.0, "head_yaw": 0.0, "head_roll": 0.0,
    "right_hip_yaw": 0.0, "right_hip_roll": 5.0, "right_hip_pitch": 26.24, "right_knee": 0.28, "right_ankle": -25.95,
}
POSES = {
    "1": ("stand", STAND),
    "2": ("sit", {**STAND, "left_hip_pitch": -70.0, "left_knee": 70.0, "left_ankle": 0.0,
                  "right_hip_pitch": 70.0, "right_knee": -70.0, "right_ankle": 0.0}),
    "3": ("look up", {**STAND, "head_pitch": 0.0}),
}

stage = omni.usd.get_context().get_stage()
joints = {}
for prim in Usd.PrimRange(stage.GetPrimAtPath(DUCK)):
    if prim.IsA(UsdPhysics.RevoluteJoint) and prim.GetName() in STAND:
        joints[prim.GetName()] = prim
missing = sorted(set(STAND) - set(joints))
if missing:
    raise RuntimeError(f"No duck joints {missing} under {DUCK}. Is your duck at {DUCK}?")


def set_pose(key):
    name, targets = POSES[key]
    for joint, deg in targets.items():
        joints[joint].GetAttribute("drive:angular:physics:targetPosition").Set(float(deg))
    print(f"Pose {key}: {name}")


def report():
    """Print target vs. actual angle (degrees) for every joint, worst first."""
    import numpy as np
    from isaacsim.core.experimental.prims import Articulation

    root = [p for p in Usd.PrimRange(stage.GetPrimAtPath(DUCK)) if p.HasAPI(UsdPhysics.ArticulationRootAPI)][0]
    duck = Articulation(root.GetPath().pathString)
    actual = dict(zip(duck.dof_names, np.degrees(duck.get_dof_positions().numpy()[0])))
    rows = []
    for joint in STAND:
        target = joints[joint].GetAttribute("drive:angular:physics:targetPosition").Get()
        rows.append((abs(actual[joint] - target), joint, target, actual[joint]))
    for err, joint, target, act in sorted(rows, reverse=True):
        print(f"{joint:16s} target {target:7.1f}  actual {act:7.1f}  error {err:4.1f} deg")


def on_key(event, *args):
    if event.type == carb.input.KeyboardEventType.KEY_PRESS:
        key = {carb.input.KeyboardInput.KEY_1: "1", carb.input.KeyboardInput.KEY_2: "2",
               carb.input.KeyboardInput.KEY_3: "3", carb.input.KeyboardInput.KEY_4: "4",
               carb.input.KeyboardInput.KEY_5: "5", carb.input.KeyboardInput.KEY_0: "0"}.get(event.input)
        if key == "0":
            report()
        elif key in POSES:
            set_pose(key)
    return True


# Replace the subscription from an earlier run of this script, if any.
old = getattr(builtins, "_duck_pose_keys", None)
if old:
    old[0].unsubscribe_to_keyboard_events(old[1], old[2])
app_window = omni.appwindow.get_default_app_window()
if app_window:
    keyboard = app_window.get_keyboard()
    inp = carb.input.acquire_input_interface()
    builtins._duck_pose_keys = (inp, keyboard, inp.subscribe_to_keyboard_events(keyboard, on_key))
    print("Keys switch poses: " + ", ".join(f"{k} {n}" for k, (n, _) in POSES.items()) + ". Key 0 reports angles during Play.")
set_pose("1")
