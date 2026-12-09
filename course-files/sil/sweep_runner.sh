#!/usr/bin/env bash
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

# Isaac ROS terminal half of the walk sweep. Start this first, from ~/microduck/sil.
#
#   ./sweep_runner.sh
#
# sweep_sim.sh (in the Sim terminal) writes runs/.next before each walk. For every walk this script
# starts a fresh microduck_runner at that walk's speed, waits for the walk's result.json, then stops
# the runner. A fresh runner every time is the point: it keeps its first timestamp and last action.
# Stops when sweep_sim.sh writes runs/.sweep_done. Ctrl+C stops it at any time.
set -um     # -m: job control, so the background runner gets its own process group and listens for Ctrl+C
RUNS=${RUNS:-runs}
POLICY=${POLICY:-duck_walk.onnx}
VEL_DELAY=${VEL_DELAY:-1}
mkdir -p "$RUNS"
rm -f "$RUNS/.next" "$RUNS/.sweep_done"
pid=""
stop_runner() { [ -n "$pid" ] && { kill -INT -- "-$pid" 2>/dev/null; wait "$pid" 2>/dev/null; }; pid=""; }
trap 'stop_runner; exit 130' INT TERM
echo "sweep_runner: waiting for sweep_sim.sh"
while [ ! -e "$RUNS/.sweep_done" ]; do
  if [ -s "$RUNS/.next" ]; then
    read -r name vx < "$RUNS/.next"
    rm -f "$RUNS/.next"
    echo "sweep_runner: $name at $vx m/s"
    ros2 run duck_demo microduck_runner --ros-args -p use_sim_time:=true \
      -p policy:="$POLICY" -p vel_delay:="$VEL_DELAY" -p vx:="$vx" > /dev/null 2>&1 &
    pid=$!
    # a new .next means the sim moved on (for example the last walk crashed), so never wait past it
    while [ ! -e "$RUNS/$name/result.json" ] && [ ! -e "$RUNS/.sweep_done" ] && [ ! -s "$RUNS/.next" ]; do sleep 0.5; done
    sleep 1
    stop_runner
  else
    sleep 0.5
  fi
done
echo "sweep_runner: done"
