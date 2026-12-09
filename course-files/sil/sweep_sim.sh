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

# Sim terminal half of the walk sweep. Run from the Isaac Sim folder, after sweep_runner.sh is waiting.
#
#   ~/microduck/sil/sweep_sim.sh "0.25" "1.0 0.2 0.1 0.06" "1 2 3"
#                                 ^speeds   ^frictions        ^seeds
#
# Runs one 30 s walk per speed, friction and seed (`sim_demo.py --walk-test`), saved in
# runs/vx<speed>_f<friction>_s<seed>, then prints a verdict for each with walk_verdict.py.
set -u
SPEEDS=${1:-0.25}
FRICTIONS=${2:-1.0 0.2 0.1 0.06}
SEEDS=${3:-1 2 3}
SIL=${SIL:-$HOME/microduck/sil}
PY=${PY:-./python.sh}
RUNS=${RUNS:-$SIL/runs}
mkdir -p "$RUNS"
rm -f "$RUNS/.sweep_done"
for vx in $SPEEDS; do
  for f in $FRICTIONS; do
    for s in $SEEDS; do
      name="vx${vx}_f${f}_s${s}"
      [ -e "$RUNS/$name/result.json" ] && { echo "skip $name (already done)"; continue; }
      for try in 1 2 3; do          # a walk that leaves no result.json (a crashed launch) is run again
        echo "$name $vx" > "$RUNS/.next"
        echo "== $name"
        $PY "$SIL/sim_demo.py" --scene "$SIL/sil-02-start.usda" --walk-test --no-camera \
          --seconds 31 --friction "$f" --seed "$s" --out "$RUNS/$name" ${SIM_ARGS:-} > "$RUNS/$name.log" 2>&1
        [ -e "$RUNS/$name/result.json" ] && break
        echo "no result.json, trying again"
      done
      [ -e "$RUNS/$name/result.json" ] && python3 "$SIL/walk_verdict.py" "$RUNS/$name/result.json" | sed -n 2p
    done
  done
done
touch "$RUNS/.sweep_done"
echo "sweep done: python3 $SIL/walk_verdict.py $RUNS/vx*/result.json"
