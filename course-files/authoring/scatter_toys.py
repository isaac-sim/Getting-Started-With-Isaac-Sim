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

"""Scatter toys across the Microduck playroom (Assembling the Playroom).


Writes a small USD layer (default toys_layout.usda beside this script) whose default prim
/Toys holds N toys referenced by URL (SimReady Central @ a72e6a7, CC-BY-4.0, and the
Isaac Sim 6.2 asset root). The playroom references it at /World/Toys.

Deterministic: the same --seed gives the same layout. SDG can call sample() with other
seeds to randomize. Needs only Python 3 (it writes text; no USD library).

    python3 scatter_toys.py --seed 7 --count 16 --out ~/microduck/authoring/milestones/toys_layout.usda

Keep-out zones (world meters, duck at the origin facing +X, ball at x 0.5, person at x 1.8):
the duck-ball-person lane plus the duck's-eye camera's line of sight, the standing
person, the furniture in /World/Room, the distractors and the parked /World/Balls.
"""
import argparse, json, math, os, random

REV = "a72e6a76d53501cbf5a719910a674eb2c1f6f161"
SR = "https://huggingface.co/datasets/nvidia/simready-assets/resolve/%s/%%s/simready_usd/sm_%%s_01.usd" % REV
IS = "https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/6.2/Isaac/"

AV = "https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/ArchVis/Residential/"

# kind -> (url, footprint radius m, z offset so the toy rests on the floor, extra USDA body or "")
# Sizes read with usd-core (playroom-notes.md). SimReady origins are at the bottom (z 0).
# Recognizable toys only: SimReady toys, Isaac Sim 6.2 colored blocks, toy truck, teddy bear,
# Rubik's cube and the ArchVis water gun.
PHYSX = 'variants = {\n            string PhysX = "Enabled"\n        }'
POOL = {
    "Marble": (SR % ("toy_marble_a01", "toy_marble_a01"), 0.03, 0.0, PHYSX),
    "MarbleB": (SR % ("toy_marble_a02", "toy_marble_a02"), 0.03, 0.0, PHYSX),
    "WoodBlock": ((SR % ("primitives_block_wood_a01", "primitives_block_wood_a01")) + "a", 0.12, 0.0, PHYSX),
    "MiniBasket": (SR % ("storage_basket_plastic_mini_a01", "storage_basket_plastic_mini_a01"), 0.11, 0.0, PHYSX),
    # Isaac Sim 6.2 Props/Blocks: 47 mm cubes, rigid body + collider as shipped, origin at the center.
    "BlockRed": (IS + "Props/Blocks/red_block.usd", 0.04, 0.0235, ""),
    "BlockYellow": (IS + "Props/Blocks/yellow_block.usd", 0.04, 0.0235, ""),
    "BlockBlue": (IS + "Props/Blocks/blue_block.usd", 0.04, 0.0235, ""),
    "BlockGreen": (IS + "Props/Blocks/green_block.usd", 0.04, 0.0235, ""),
    # Isaac Sim 6.2: toy truck ships rigid (0.05 kg) with a mesh collider, origin at its center.
    "ToyTruck": (IS + "IsaacLab/Objects/ToyTruck/toy_truck.usd", 0.07, 0.033, ""),
    # Teddy bear (the plush) ships with mass but no collider: give it a static convex-hull collider.
    "TeddyBear": (IS + "IsaacLab/Objects/Teddy_Bear/teddy_bear.usd", 0.15, 0.004,
                  'over "geometry"\n        {\n            over "bear" (\n                prepend apiSchemas = ["PhysicsCollisionAPI", "PhysicsMeshCollisionAPI"]\n            )\n            {\n                uniform token physics:approximation = "convexHull"\n            }\n        }'),
    # Rubik's cube ships with no physics: make it a 0.09 kg rigid body (guess) with a box-like hull.
    "RubiksCube": (IS + "Props/Rubiks_Cube/rubiks_cube.usd", 0.06, 0.037,
                   'over "RubikCube" (\n            prepend apiSchemas = ["PhysicsCollisionAPI", "PhysicsMeshCollisionAPI"]\n        )\n        {\n            uniform token physics:approximation = "convexHull"\n        }'),
    # ArchVis water gun: centimeters, no physics. A "Units" Xform under the pose scales it to meters
    # (lying on its side); static convex-hull collider only (no rigid body). 0.50 x 0.32 x 0.08 m.
    "WaterGun": (AV + "Entertainment/Toys/WaterGun.usd", 0.3, 0.042,
                 'over "WaterGun" (\n            prepend apiSchemas = ["PhysicsCollisionAPI", "PhysicsMeshCollisionAPI"]\n        )\n        {\n            uniform token physics:approximation = "convexHull"\n        }'),
}
UNITS = {"WaterGun": "(0.01, 0.01, 0.01)|(0, 0, 0)"}  # kind -> scale | rotateXYZ for cm assets (water gun lies on its side: its Y-up frame puts the thin Z axis vertical)
RIGID_ON_ROOT = {"RubiksCube": 0.09}  # kind -> mass (guess) for assets that ship without a rigid body

ROOM = (-2.75, 2.75)  # floor inside the walls, less a margin
KEEP_OUT = [  # (xmin, xmax, ymin, ymax); furniture rows match /World/Room in demo_scene.usda
    (-1.7, 2.4, -0.7, 0.7),    # lane: duck's-eye camera at x -1.2, duck, ball, person
    (1.4, 2.2, -1.2, 1.2),     # around the standing person (capsule collider, r 0.2)
    (2.45, 3.0, -2.3, -0.8),   # crates red + blue (toy bins)
    (2.45, 3.0, 1.2, 2.0),     # crate yellow
    (-3.0, -2.2, 2.2, 3.0),    # storage box
    (-3.0, -1.9, -3.0, -1.9),  # armchair (reading corner)
    (0.1, 1.5, -2.65, -1.85),  # low play table
    (-1.2, -0.6, 1.6, 2.2),    # basket
    (0.6, 1.5, 0.55, 2.0),     # parked /World/Balls and distractor ring B
    (0.5, 1.1, -1.1, -0.6),    # distractor wooden ball
    (0.05, 0.55, 0.55, 1.05),  # distractor ring A
    (-1.15, -0.05, -3.0, -2.6),  # Tetrimino shelf
    (-0.2, 1.8, -2.0, -1.45),  # kid chairs at the play table
    (2.3, 3.0, -3.0, -2.3),    # floor lamp corner
    (-2.9, -0.2, 0.3, 2.85),   # ArchVis blue rug (visual only; keep toys off it so it reads as a rug)
]


def _free(x, y, r, placed):
    for (a, b, c, d) in KEEP_OUT:
        if a - r < x < b + r and c - r < y < d + r:
            return False
    return all(math.hypot(x - px, y - py) > r + pr + 0.08 for px, py, pr in placed)


def sample(seed=7, count=16):
    """Deterministic list of dicts: name, kind, url, x, y, z, yaw_deg."""
    rng = random.Random(seed)
    kinds = sorted(POOL)
    out, placed = [], []
    for i in range(count):
        kind = kinds[i % len(kinds)] if i < len(kinds) else rng.choice(kinds)
        url, r, z, _ = POOL[kind]
        for _ in range(2000):
            x, y = rng.uniform(*ROOM), rng.uniform(*ROOM)
            if _free(x, y, r, placed):
                break
        else:
            raise RuntimeError("no free spot for %s" % kind)
        placed.append((x, y, r))
        out.append(dict(name="Toy%02d_%s" % (i, kind), kind=kind, url=url, x=round(x, 3), y=round(y, 3),
                        z=z, yaw_deg=round(rng.uniform(0, 360), 1)))
    return out


def to_usda(toys, seed):
    lines = ['#usda 1.0', '(', '    defaultPrim = "Toys"', '    metersPerUnit = 1', '    upAxis = "Z"',
             '    doc = "Generated by scatter_toys.py --seed %d --count %d. Do not edit; rerun the script."' % (seed, len(toys)),
             ')', '', 'def Xform "Toys"', '{']
    for t in toys:
        # The toy's pose and label sit on an outer Xform; the asset is referenced on a child "Asset".
        # Authoring xformOpOrder on the referencing prim itself would replace the asset's own root
        # ops (the teddy bear ships with a 0.01 root scale) and blow it up 100x.
        url, _, _, extra = POOL[t["kind"]]
        schemas = []
        rig = ""
        if t["kind"] in RIGID_ON_ROOT:
            schemas = ["PhysicsRigidBodyAPI", "PhysicsMassAPI"]
            rig = "            float physics:mass = %s" % RIGID_ON_ROOT[t["kind"]]
        var = (" (\n            " + extra.replace("\n", "\n    ") + "\n        )") if extra.startswith("variants") else ""
        body = ("            " + extra.replace("\n", "\n    ")) if extra and not extra.startswith("variants") else ""
        lines += ['    def Xform "%s" (' % t["name"],
                  '        prepend apiSchemas = ["SemanticsLabelsAPI:class"]', '    )', '    {',
                  '        double3 xformOp:translate = (%s, %s, %s)' % (t["x"], t["y"], t["z"]),
                  '        float xformOp:rotateZ = %s' % t["yaw_deg"],
                  '        uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:rotateZ"]',
                  '        token[] semantics:labels:class = ["toy"]', '']
        ind = ""
        if t["kind"] in UNITS:  # cm / Y-up asset: fix units on an Xform between the pose and the asset
            sc, rx = UNITS[t["kind"]].split("|")
            lines += ['        def Xform "Units"', '        {', '            float3 xformOp:scale = %s' % sc,
                      '            float3 xformOp:rotateXYZ = %s' % rx,
                      '            uniform token[] xformOpOrder = ["xformOp:rotateXYZ", "xformOp:scale"]', '']
            ind = "    "
        head = ind + '        def "Asset" ('
        refs = [ind + '            prepend references = @%s@' % url]
        if schemas:
            refs.insert(0, '            prepend apiSchemas = [%s]' % ", ".join('"%s"' % x for x in schemas))
        if var:
            refs.append('            variants = {\n                string PhysX = "Enabled"\n            }')
        lines += [head] + refs + [ind + '        )', ind + '        {']
        lines += [rig] if rig else []
        lines += [("\n".join(ind + l for l in body.split("\n")))] if body else []
        lines += [ind + '        }'] + (['        }'] if ind else []) + ['    }', '']
    lines += ['}', '']
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--count", type=int, default=16)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "toys_layout.usda"))
    a = ap.parse_args()
    toys = sample(a.seed, a.count)
    open(a.out, "w").write(to_usda(toys, a.seed))
    print(json.dumps(toys, indent=1))
