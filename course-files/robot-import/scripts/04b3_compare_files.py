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

# Script Editor snippet (Window > Script Editor): compare two step files and list every
# attribute or relationship that differs, grouped by kind. Open work/microduck_02_appearance.usd first;
# the snippet compares it with microduck_01_import.usd in the same folder. Edit OLD_NAME if yours has another name.
from collections import Counter
from pathlib import Path

import omni.usd
from pxr import Sdf, Usd

# ---- Settings --------------------------------------------------------------------------------------------
OLD_NAME = "microduck_01_import.usd"  # the file to compare with, in the same folder as the open file
# ----------------------------------------------------------------------------------------------------------

NEW = Path(omni.usd.get_context().get_stage().GetRootLayer().realPath)
OLD = NEW.parent / OLD_NAME


def props(path):
    stage = Usd.Stage.Open(Sdf.Layer.OpenAsAnonymous(str(path)))  # the saved file, not the open stage
    out = {}
    robot = stage.GetDefaultPrim().GetPath()  # only the duck: Isaac Sim adds render settings when it saves
    for prim in stage.TraverseAll():
        if not prim.GetPath().HasPrefix(robot):
            continue
        for attr in prim.GetAttributes():
            out[(str(prim.GetPath()), attr.GetName())] = attr.Get()
        for rel in prim.GetRelationships():
            out[(str(prim.GetPath()), rel.GetName())] = tuple(rel.GetTargets())
    return out


def kind(name):
    if name.startswith("inputs:") or name.startswith("outputs:") or name.startswith("material:"):
        return "material"
    if name.startswith(("physics:", "physx", "drive:", "newton:", "mjc:", "isaac:")):
        return "physics"
    if name.startswith("xformOp") or name == "xformOpOrder":
        return "transform"
    if name in ("points", "faceVertexIndices", "faceVertexCounts", "normals", "extent"):
        return "geometry"
    return "other"


old, new = props(OLD), props(NEW)
changed = [k for k in old.keys() & new.keys() if old[k] != new[k]]
added, removed = new.keys() - old.keys(), old.keys() - new.keys()
print(f"{len(old)} entries in {OLD.name}, {len(new)} in {NEW.name}")
print(f"added {len(added)}, removed {len(removed)}, changed {len(changed)}")
for k, n in sorted(Counter(kind(name) for _, name in changed).items()):
    print(f"  changed {k}: {n}")
for prim_path, name in sorted(changed):
    if kind(name) != "material":
        print("  NOT A MATERIAL:", prim_path, name, old[(prim_path, name)], "->", new[(prim_path, name)])
