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

# Turn On Instanceable: make every part of the finished duck instanceable, and keep all your edits.
# Open in Window > Script Editor (File > Open) and press Run (Ctrl+Enter), with the timeline stopped.
# Also runs headless: ./python.sh turn_on_instanceable.py [scene.usda] [my_microduck.usda]
#
# A part is a prim that holds only meshes and materials: no rigid body, joint or sensor. An instanceable
# part shares one copy of its contents with every identical part. USD ignores any edit made *inside* an
# instance, so the script first moves the part's contents, with your edits in them, into
# my_microduck_parts.usda beside my_microduck.usda. Identical parts share one prototype there. Each part
# then references its prototype and gets Instanceable turned on. Parts that are already instanceable, as
# the URDF importer leaves them, are left alone.
#
# The script compares every attribute value of the duck before and after. If one value changed, it
# restores both files and raises an error.
import os
import sys

from pxr import Sdf, Usd, UsdGeom, UsdPhysics

DUCK_FILE = "~/microduck/robot-import/my_microduck.usda"
SIDECAR_NAME = "my_microduck_parts.usda"
SIDECAR_ROOT = Sdf.Path("/Parts")
PART_TYPES = {"Xform", "Mesh", "Scope", "Material", "Shader", "GeomSubset", ""}


def snapshot(stage, root_path):
    """Every composed attribute value, relationship target and applied schema under the duck."""
    out = {}
    for prim in Usd.PrimRange(stage.GetPrimAtPath(root_path), Usd.TraverseInstanceProxies()):
        rec = {"type": prim.GetTypeName(), "apis": tuple(prim.GetAppliedSchemas())}
        for attr in prim.GetAttributes():
            rec[attr.GetName()] = attr.Get()
        for rel in prim.GetRelationships():
            rec[rel.GetName()] = tuple(rel.GetTargets())
        out[str(prim.GetPath())] = rec
    return out


def differences(before, after):
    diffs = []
    for path in sorted(set(before) | set(after)):
        a, b = before.get(path), after.get(path)
        if a is None or b is None:
            diffs.append(f"{path}: prim {'added' if a is None else 'missing'}")
            continue
        for key in sorted(set(a) | set(b)):
            if key not in a or key not in b or a[key] != b[key]:
                diffs.append(f"{path}.{key}")
    return diffs


def retarget(layer, root, old, new):
    """Rewrite relationship targets and connections under root that point inside old to point inside new.

    A shared prototype is its own tree, so a material binding inside it must name the prototype's copy of
    the material, not the original path in the duck.
    """
    def fix(items):
        return [p.ReplacePrefix(old, new) if p.HasPrefix(old) else p for p in items]

    def walk(spec):
        for prop in spec.properties:
            lst = prop.targetPathList if isinstance(prop, Sdf.RelationshipSpec) else prop.connectionPathList
            for name in ("explicitItems", "addedItems", "prependedItems", "appendedItems"):
                items = getattr(lst, name)
                if items:
                    setattr(lst, name, fix(items))
        for child in spec.nameChildren:
            walk(child)

    walk(layer.GetPrimAtPath(root))


def is_part(prim):
    """True if everything under the prim is a mesh or a material, so it can be shared."""
    if prim.GetTypeName() not in ("Xform", ""):
        return False
    has_mesh = False
    for p in Usd.PrimRange(prim):
        if p.GetTypeName() not in PART_TYPES:
            return False
        if p.HasAPI(UsdPhysics.RigidBodyAPI) or p.HasAPI(UsdPhysics.ArticulationRootAPI):
            return False
        has_mesh = has_mesh or p.IsA(UsdGeom.Mesh)
    return has_mesh


def count_instances(stage, root_path):
    """Instanceable prims under the duck. A part's meshes inside it are not counted again."""
    count, stack = 0, list(stage.GetPrimAtPath(root_path).GetChildren())
    while stack:
        prim = stack.pop()
        if prim.IsInstance():
            count += 1
        else:
            stack.extend(prim.GetChildren())
    return count


def find_parts(stage, root_path):
    """The topmost shareable prims under the duck that are not instanceable yet."""
    parts = []
    stack = list(stage.GetPrimAtPath(root_path).GetChildren())
    while stack:
        prim = stack.pop()
        if prim.IsInstance():
            continue
        if is_part(prim):
            parts.append(prim)
        else:
            stack.extend(prim.GetChildren())
    return parts


def run(stage, duck_file):
    duck_file = os.path.abspath(os.path.expanduser(duck_file))
    root_path = next((p for p in ("/World/Duck", "/microduck") if stage.GetPrimAtPath(p)), None)
    if root_path is None:
        raise RuntimeError("No duck at /World/Duck. Open your scene first.")
    layer = Sdf.Layer.FindOrOpen(duck_file)
    if layer is None or layer not in stage.GetUsedLayers():
        raise RuntimeError(f"The duck at {root_path} does not use {duck_file}.")

    parts = find_parts(stage, root_path)
    if not parts:
        total = count_instances(stage, root_path)
        print(f"{total} parts instanceable. Nothing to change.")
        return total

    before = snapshot(stage, root_path)
    backup = Sdf.Layer.CreateAnonymous()
    backup.TransferContent(layer)
    side_path = os.path.join(os.path.dirname(duck_file), SIDECAR_NAME)
    side_is_new = not os.path.exists(side_path)
    side = Sdf.Layer.FindOrOpen(side_path) or Sdf.Layer.CreateNew(side_path)
    side_backup = Sdf.Layer.CreateAnonymous()
    side_backup.TransferContent(side)
    prototypes = {}  # exported text -> prototype path in the sidecar

    try:
        for prim in parts:
            spec = next((s for s in prim.GetPrimStack() if s.layer == layer), None)
            if spec is None:
                raise RuntimeError(f"{prim.GetPath()} is not defined in {duck_file}.")
            children = list(spec.nameChildren)
            if children:
                # One probe copy per part tells identical parts apart.
                probe = Sdf.Layer.CreateAnonymous()
                Sdf.CreatePrimInLayer(probe, "/P").specifier = Sdf.SpecifierDef
                for child in children:
                    Sdf.CopySpec(layer, spec.path.AppendChild(child.name), probe, Sdf.Path("/P").AppendChild(child.name))
                retarget(probe, "/P", spec.path, Sdf.Path("/P"))
                key = probe.ExportToString()
                if key not in prototypes:
                    proto = SIDECAR_ROOT.AppendChild(f"part_{len(prototypes) + 1:02d}")
                    Sdf.CreatePrimInLayer(side, proto).specifier = Sdf.SpecifierDef
                    for child in children:
                        Sdf.CopySpec(layer, spec.path.AppendChild(child.name), side, proto.AppendChild(child.name))
                    retarget(side, proto, spec.path, proto)
                    prototypes[key] = proto
                for child in children:
                    batch = Sdf.BatchNamespaceEdit()
                    batch.Add(Sdf.NamespaceEdit.Remove(spec.path.AppendChild(child.name)))
                    if not layer.Apply(batch):
                        raise RuntimeError(f"Could not move the contents of {spec.path}.")
                spec.referenceList.prependedItems.append(Sdf.Reference(f"./{SIDECAR_NAME}", prototypes[key]))
            spec.instanceable = True

        diffs = differences(before, snapshot(stage, root_path))
        if diffs:
            raise RuntimeError(
                f"{len(diffs)} values changed, for example {diffs[:3]}. An edit made outside {os.path.basename(duck_file)} "
                "(in your scene, for example) is ignored once a part is instanceable. Nothing was saved.")
    except Exception:
        layer.TransferContent(backup)
        side.TransferContent(side_backup)
        if side_is_new and os.path.exists(side_path):
            os.remove(side_path)
        raise

    if prototypes:
        side.Save()
    layer.Save()
    total = count_instances(stage, root_path)
    print(f"{total} parts instanceable ({len(parts)} turned on now, {len(prototypes)} shared prototypes in {SIDECAR_NAME})")
    print(f"Compared {sum(len(r) for r in before.values())} values before and after: 0 differences")
    return total


if __name__ == "__main__":
    try:
        import omni.usd
        run(omni.usd.get_context().get_stage(), DUCK_FILE)
    except ImportError:
        run(Usd.Stage.Open(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else DUCK_FILE)
