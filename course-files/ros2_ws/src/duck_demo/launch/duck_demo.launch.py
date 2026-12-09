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

"""The Microduck demo, ROS 2 side: one launch file for two behaviors (behavior:=ball, the ball game, the default;
behavior:=follow, follow a walking person), the robot nodes and one test tool.

  ros2 launch duck_demo duck_demo.launch.py perception:=gt|detector [behavior:=ball|follow] [policy:=duck_walk.onnx] [vel_delay:=1]
                                    [yaw_remap:=false] [model:=duck] [check:=true] [check_out:=/path/result.json]
                                    [backend:=onnxruntime|tensorrt] [lockstep:=true] [stats_file:=/path/stats.json]

  backend     detector backend (duck_perception's perception_node): tensorrt on a Jetson
  lockstep    false = no frame_done relay, so the sim never waits for the detector (real time / HIL)
  stats_file  policy_runner writes its timing stats there at shutdown (Ctrl+C, or the end of the run)
  check       with check:=true the launch ends 2 s after delivery_check writes its result
  tracker     true = also start person_tracker (/person_estimate -> Kalman filter -> /person_track, JSON).
              tracker_params = space-separated key:=value pairs (person_kf.DEFAULTS keys, no spaces in values),
              e.g. tracker_params:="gate_chi2:=9.21 lost_s:=1.5"
  behavior    ball (default) = the ball game (ball_game + delivery_check).
              follow = follow the walking person: follow_person in place of ball_game, person_tracker always
              on, no delivery_check (check:= is ignored); the sim needs --walker.
              follow_params = space-separated key:=value pairs for follow_person (follow_ctrl.DEFAULTS keys), e.g.
              follow_params:="target_dist:=0.85". follow_out:=/path.jsonl logs every /follow/state message.
              The detector gets person_clip:=anchor (a person box cut by the bottom of the frame is capped at the
              last whole-box floor points); person_clip:=width uses the width rule alone, none the plain ray cast.
              Out: /cmd_vel, /follow/state (JSON: state following|holding|too-close|searching, distance, ...).

  pitch_offset_deg  detector only: the ray cast believes the head camera is tilted this many degrees further down than
              TF says (a wrong mount value). Default 0 = off. Used by the SIL "wrong camera pitch" fault.

  perception      perception:=gt       gt_perception (truth from /sim/ball, /sim/person; test stand-in)
                  perception:=detector perception_node, from the duck_perception package (detector + ground-plane ray cast)
  ball_game       ball_game         estimates -> /cmd_vel + /policy_select   (behavior:=ball)
  follow_person   follow_person     /person_track -> /cmd_vel + /follow/state   (behavior:=follow)
  person_tracker  person_tracker    tracker:=true or behavior:=follow: /person_estimate -> /person_track
  policy_runner   microduck_runner  /imu + /joint_states + /cmd_vel -> /joint_command (walk or kick policy)
  delivery_check  delivery_check    test tool: scores the game from sim truth; check:=false to leave it out

The sim (sim_demo.py, Isaac Sim) publishes /clock, so everything runs with use_sim_time:=true.
Each node is an executable of the duck_demo or duck_perception package, so build the workspace first
(colcon build --symlink-install in ros2_ws, then source install/setup.bash). The nodes run with whatever python the
shell has, so activate the venv (onnxruntime, opencv-python-headless, numpy<2) before you build and launch.
Policies, a matched pair trained in Isaac Lab and committed in sil/policies/: duck_walk.onnx walks and
kick_right.onnx kicks; the runner loads kick_right.onnx (and kick_left.onnx, if there is one; otherwise it mirrors
the right kick) from the walk policy's folder. Both take vel_delay:=1 and wz as is (yaw_remap:=false). sim_demo.py
runs the game with its default --action-delay 4 (physics steps, one control tick).
A bare file name is looked up in $MICRODUCK_SIL, the current folder, ~/microduck/sil and
/workspaces/isaac_ros-dev/microduck/sil; a path is used as given. fine_policy:=other.onnx adds an optional
second walk policy for the line-up before a kick.
"""
import os

import yaml
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, OpaqueFunction, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.substitutions import LaunchConfiguration as LC
from launch_ros.actions import Node

POLICY_DIRS = [os.environ.get("MICRODUCK_SIL", ""), os.getcwd(), os.path.expanduser("~/microduck/sil"),
               "/workspaces/isaac_ros-dev/microduck/sil"]


def policy_path(name):
    """A bare policy file name -> the first folder in POLICY_DIRS that has it; a path is used as given."""
    if os.path.isabs(name) or os.sep in name:
        return os.path.abspath(os.path.expanduser(name))
    for d in filter(None, POLICY_DIRS):
        if os.path.exists(os.path.join(d, name)):
            return os.path.join(d, name)
    raise FileNotFoundError(f"{name} not found in {[d for d in POLICY_DIRS if d]}")


# policy, vel_delay, yaw_remap and person_clip default to "" = per behavior. Ball: duck_walk.onnx, 1, false, none.
# Follow: duck_walk.onnx, 1, false, anchor (the person is about 0.8 m away, where the feet drop out of the frame and
# the plain ray cast reads long).
AUTO = {"ball": {"policy": "duck_walk.onnx", "vel_delay": "1", "yaw_remap": "false", "person_clip": "none"},
        "follow": {"policy": "duck_walk.onnx", "vel_delay": "1", "yaw_remap": "false", "person_clip": "anchor"}}
ARGS = {"perception": "gt", "behavior": "ball", "policy": "", "vel_delay": "", "yaw_remap": "", "model": "duck",
        "walk_vx": "0.35", "check": "true", "check_out": "", "timeout": "140.0", "check_s": "0.0",
        "gt_fov_deg": "0.0", "ball_radius": "0.06", "person_offset": "0.11", "fine_policy": "",
        "pitch_offset_deg": "0.0", "backend": "onnxruntime", "lockstep": "true", "stats_file": "",
        "tracker": "false", "game_params": "", "perc_params": "", "runner_params": "", "ball_score": "0.0", "stamp_shift": "0.0", "box_log": "", "tracker_params": "", "follow_params": "", "person_clip": "", "follow_out": ""}


def node(executable, name, params, package="duck_demo"):
    """One node. Parameter values come in as strings, and read as YAML, like `-p key:=value` on the command line."""
    typed = {k: (yaml.safe_load(v) if v != "" and isinstance(v, str) else v) for k, v in params.items()}
    return Node(package=package, executable=executable, name=name, output="screen",
                parameters=[{"use_sim_time": True, **typed}])


def nodes(context):
    a = {k: LC(k).perform(context) for k in ARGS}
    if a["behavior"] not in AUTO:
        raise ValueError("behavior:=ball or behavior:=follow")
    follow = a["behavior"] == "follow"
    for k, v in AUTO[a["behavior"]].items():
        a[k] = a[k] or v
    if a["perception"] == "gt":
        perception = node("gt_perception", "perception", {"fov_deg": a["gt_fov_deg"]})
    elif a["perception"] == "detector":
        perception = node("perception_node", "perception",
                          {"model": a["model"], "backend": a["backend"], "ball_radius": a["ball_radius"],
                           "camera_pitch_offset_deg": str(float(a["pitch_offset_deg"])),
                           "person_offset": a["person_offset"], "person_clip": a["person_clip"],
                           **({"box_log": a["follow_out"].replace(".jsonl", "_det.jsonl")} if a["follow_out"] else {}),
                           **({"box_log": a["box_log"]} if a["box_log"] else {}),
                           "ball_score": a["ball_score"], "stamp_shift": a["stamp_shift"],
                           **dict(kv.split(":=", 1) for kv in a["perc_params"].replace(",", " ").split())},
                          package="duck_perception")
        pp = {"stamp_shift": a["stamp_shift"], **dict(kv.split(":=", 1) for kv in a["perc_params"].replace(",", " ").split())}
        frame_done = node("frame_done", "frame_done", {"stamp_shift": pp.get("stamp_shift", "0.0")})   # test harness: lets the sim wait for the detector
    else:
        raise ValueError("perception:=gt or perception:=detector")
    # lockstep:=false drops frame_done; sim_demo.py then doesn't wait for the detector (real time, e.g. HIL on a Jetson)
    sync = a["perception"] == "detector" and a["lockstep"].lower() == "true"
    if follow:
        behavior = node("follow_person", "follow_person",
                        {"yaw_remap": a["yaw_remap"], **({"out": a["follow_out"]} if a["follow_out"] else {}),
                         **dict(kv.split(":=", 1) for kv in a["follow_params"].replace(",", " ").split())})
    else:
        behavior = node("ball_game", "ball_game", {"perception": a["perception"], "yaw_remap": a["yaw_remap"],
                                                      "walk_vx": a["walk_vx"], "ball_radius": a["ball_radius"],
                                                      "fine_slot": str(bool(a["fine_policy"])).lower(),
                                                      **dict(kv.split(":=", 1) for kv in a["game_params"].replace(",", " ").split())})
    out = [perception] + ([frame_done] if sync else []) + [
           behavior,
           node("microduck_runner", "policy_runner", {"policy": policy_path(a["policy"]),
                                                         "vel_delay": a["vel_delay"], "heading_hold": "0.0",
                                                         "start_after": "0.0",
                                                         **dict(kv.split(":=", 1) for kv in a["runner_params"].replace(",", " ").split()),
                                                         **({"stats_file": a["stats_file"]} if a["stats_file"] else {}),
                                                         **({"fine_policy": policy_path(a["fine_policy"])}
                                                            if a["fine_policy"] else {})})]
    if a["tracker"].lower() == "true" or follow:
        out.append(node("person_tracker", "person_tracker",
                        dict(kv.split(":=", 1) for kv in a["tracker_params"].replace(",", " ").split())))
    if a["check"].lower() == "true" and not follow:
        check = node("delivery_check", "delivery_check", {"timeout": a["timeout"], "check_s": a["check_s"],
                                                              **({"out": a["check_out"]} if a["check_out"] else {})})
        # delivery_check exits after its result, and the whole launch shuts down with it (one launch per seed)
        out += [check, RegisterEventHandler(OnProcessExit(target_action=check, on_exit=[EmitEvent(event=Shutdown())]))]
    return out


def generate_launch_description():
    return LaunchDescription([DeclareLaunchArgument(k, default_value=v) for k, v in ARGS.items()]
                             + [OpaqueFunction(function=nodes)])
