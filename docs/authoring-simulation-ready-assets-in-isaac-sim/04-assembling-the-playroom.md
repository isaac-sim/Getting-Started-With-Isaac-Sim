---
pager-prev: 03d-optional-loading-a-nurec-room
pager-next: 05-conclusion
---

# Assembling the Playroom

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

The next modules all use the same playroom scene. It needs the duck, ball, person, toys, and floor in their proper places. Everything must also remain stable when we press **Play**.

**Predict:** Each asset passed its individual checks. What could still go wrong when we put them together?

:::{dropdown} Answer

Assets can interfere with one another. If a toy overlaps a bin, or the duck's feet intersect the floor, the physics engine pushes the overlapping bodies apart when simulation starts. If the floor falls, everything resting on it falls too. An asset that works alone can still cause problems in the assembled scene.

:::

```{figure} images/04-playroom-overview.jpg
:alt: The finished playroom from a high corner. The Microduck stands on a square play mat of pastel foam tiles, with the blue 12 cm ball in front of it and a woman standing across the mat. Around them are toy crates along the back wall, a play table with two chairs, a shelf with books and toys, a floor lamp, a window, two posters, an armchair, a blue patterned rug, and toys scattered on the floor: teddy bears, a water gun, toy trucks and blocks.
:width: 100%

The playroom we assemble on this page, from its overview camera.
```

## Scene vs. Assets

Rather than copying everything into one file, we reference each asset from its original file. The scene records which assets to load and where to place them.

Later modules find objects by their exact prim paths. If we rename the ball or change the duck's path, those scripts may no longer find them. Treat these paths as a contract:

| Prim path | What it is | Used by |
| --- | --- | --- |
| `/World/Duck` | your duck, referenced from the Building module | every later module |
| `/World/Duck/Geometry/trunk_base/neck/neck_pitch/yaw_roll_motion/jaw_soft/head_camera/Camera` | the head camera | Software-in-the-Loop, Synthetic Data |
| `/World/Ball120` | the main 12 cm ball | Software-in-the-Loop |
| `/World/Balls/*` | the other balls, inactive | Synthetic Data |
| `/World/Person`, `/World/Person/Collider` | the standing person and their capsule | Software-in-the-Loop, Synthetic Data |
| `/World/Toys/ToyNN_<Kind>` | the scattered toys | Synthetic Data |
| `/World/Floor`, `/World/Looks/playroom_floor`, `/World/Looks/floor_slick` | the floor and its two physics materials | Software-in-the-Loop |
| `/World/Room/*` | walls, mat, furniture | Synthetic Data (restyled) |

The duck from the Building module already includes the head camera at that path, with the same lens settings. The additional balls under `/World/Balls` come from [Testing Props](01b-testing-props.md). They are included in `authoring-04-end.usda` but are not tested by the playroom check.

![The Stage panel of the finished playroom, authoring-04-end.usda, with World expanded. The top-level prims the contract names are boxed: Looks, Floor, Duck, Ball120, Person, Room, Balls and Toys. The unboxed rows are PhysicsScene, Ball70 and PersonWalker (inactive), Distractors, the lights and the two cameras.](images/04-stage-contract.png)

The finished scene also includes objects outside this contract: another ball, a walking person, and some distractors. Later modules will use them.

## Place the Assets

1. The starter scene, the finished playroom and their supporting files are already in `~/microduck/authoring/milestones/` from Get the Course Files. The finished scene depends on `duck_colors.usda`, `person_idle_pose.usda`, `toys_layout.usda` and the `textures` subfolder, so leave them in place.
2. Open `~/microduck/authoring/milestones/authoring-04-start.usda`, the starter scene with the floor, walls, lights, physics materials and overview camera.
3. Save it as `~/microduck/authoring/milestones/playroom.usda`.

Use the table below to add the assets. For each item, right-click its parent prim (`World` for top-level objects, or `Room` for furniture), select **Add > Reference**, and give the new prim the listed name. Choose **+ Add Transforms**, then enter the **Translate** and **Rotate** values. For SimReady assets, also set the **PhysX** variant to **Enabled**.

Each SimReady asset uses the same URL format. Replace `NAME` with its name from the table:

```{code-block} text
:class: view-code

https://huggingface.co/datasets/nvidia/simready-assets/resolve/a72e6a76d53501cbf5a719910a674eb2c1f6f161/NAME/simready_usd/sm_NAME_01.usd
```

The person and play mat are exceptions. They are prims inside `authoring-04-end.usda`, not standalone asset files. Reference `authoring-04-end.usda` and enter each item's path in **Prim Path**. Both are already positioned and configured, so you can skip their transform values. The person is the Isaac Sim 6.2 `F_Business_02` character in a standing pose, with a static capsule `Collider` (radius 0.2 m, 1.8 m tall overall). The rug is the foam-tile play mat.

| Prim path | File or URL | Translate (m) | Rotate Z (°) | Why there |
| --- | --- | --- | --- | --- |
| `/World/Duck` | `../../robot-import/my_microduck.usda` | (0, 0, 0.125) | 0 | at the origin facing +X; feet on the floor |
| `/World/Ball120` | your `../assets/ball/ball.usda` (or the supplied [`ball.usda`](../../course-files/authoring/reference/ball.usda)) | (0.5, 0, 0.06) | 0 | half a meter ahead of the duck, resting on the floor |
| `/World/Person` | `authoring-04-end.usda`, Prim Path `/World/Person` | (1.8, 0, 0) | −90 | across the mat, facing the duck: the ball's target |
| `/World/Room/Rug` | `authoring-04-end.usda`, Prim Path `/World/Room/Rug` | (0.9, 0, 0.002) | 0 | under the duck–ball–person lane |
| `/World/Room/BinRed`, `BinBlue`, `BinYellow` | SimReady `crate_red_a01`, `crate_blue_a01`, `crate_yellow_a01` | (2.7, −1.95, 0), (2.7, −1.15, 0), (2.7, 1.6, 0) | 90 | toy bins along the back wall |
| `/World/Room/Basket` | SimReady `storage_basket_plastic_a01` | (−0.9, 1.9, 0) | 20 | the basket from the drop test |
| `/World/Room/ToyBox` | SimReady `storage_box_c01` | (−2.6, 2.6, 0) | 30 | corner toy chest |
| `/World/Room/CoffeeTable` | SimReady `furniture_table_coffee_low_a01`, **Scale** 0.9 | (0.8, −2.3, 0) | 90 | a play table by the right wall |

![The playroom with the red crate, BinRed, sitting at the origin where its reference put it. The cursor clicks BinRed in the Stage panel, then clicks + Add Transforms in the Property panel; Translate, Rotate and Scale fields appear. The cursor clicks into the Translate fields and types 2.7, −1.95 and 0. The red crate jumps from the origin to the back corner, against the back wall. The cursor types 90 into Rotate Z. The crate turns a quarter turn so its long side lies along the wall; the Transform fields read Translate (2.7, −1.95, 0) and Rotate (0, 0, 90).](videos/04-place-a-crate.mp4)

For the person and mat, use **Prim Path** to identify the prim inside `authoring-04-end.usda`:

![The References section in the Property panel. Asset Path reads ./authoring-04-end.usda and is boxed as 1; Prim Path reads /World/Person and is boxed as 2.](images/04-reference-prim-path.png){w=575px}

The finished `authoring-04-end.usda` also includes chairs, a lamp, a shelf, posters, a window, and a sofa. Use it to compare your work with the reference scene, or open it directly to skip the remaining assembly.

**Check:** every prim in the table is present and none is marked as a missing reference (a red or yellow icon in the **Stage** panel).

## Give the Duck Its Colors

The duck from the Building module still uses the same gray-white material on every visible part. We'll give it the real Microduck's default **Cream** colorway: cream-colored shells, an orange beak, and orange soles. The robot also comes in three other colorways.

We'll store the new materials and their bindings in a separate layer of the playroom scene. That way, we can change the duck's appearance without editing its original file, and switch colorways later.

If you'd rather skip these steps, right-click `/World/Duck`, choose **Add > Reference** and select the supplied `duck_colors.usda`. The finished `authoring-04-end.usda` already includes the same colors.

Two details determine whether the colors appear. First, we need to bind materials to the correct prims. The Stage panel marks each duck part with an instance icon. We bind the material to the prim with that icon, because a binding on a mesh inside it would be ignored.

Second, set the binding's **Strength**. The duck already has gray materials bound to descendant prims. Our new binding overrides them only if **Strength** is **Stronger than Descendants**.

1. In the **Layer** panel, right-click **Root Layer** and choose **Create Sublayer**.
2. Save it as `~/microduck/authoring/milestones/my_duck_colors.usda` (the supplied `duck_colors.usda` is the finished version).
3. Right-click the new layer and choose **Set Authoring Layer**. Everything we change now is written to `my_duck_colors.usda`.
4. Click an empty area of the Stage panel so nothing is selected, then choose **Create > Materials > USD Preview Surface**.
5. Rename the new material under `/World/Looks` to `DuckCream`.
6. In its shader, set **Diffuse Color** to (0.93, 0.79, 0.60).
7. Make a second preview surface the same way, name it `DuckOrange` and set its **Diffuse Color** to (0.84, 0.06, 0.00).
8. In the Stage panel, expand `/World/Duck/Geometry/trunk_base` and Ctrl-click `left_shell`, `right_shell` and, under `neck/neck_pitch/yaw_roll_motion/jaw_soft`, `top_head_shell`.
9. In the Property panel, under **Materials on selected models**, pick `/World/Looks/DuckCream` and set **Strength** to **Stronger than Descendants**.

   ![The Materials on selected models section with the Prim field reading Mixed for several selected parts. The material field reads /World/Looks/DuckCream and is boxed as 1, and Strength reads Stronger than Descendants and is boxed as 2.](images/04-material-strength.png){w=575px}

10. Select `bottom_head_shell` and `jaw` (the beak) under `jaw_soft`. Then find each foot with the Stage panel's search box: type `foot_` and Ctrl-click `foot_left` and `foot_right`, the two with the instance icon. Leave `foot_left_1` and `left_foot`, which are collision shapes.
11. Bind `DuckOrange` to all four with the same strength.
12. In the **Layer** panel, right-click **Root Layer** and choose **Set Authoring Layer**, so the rest of the page writes to `playroom.usda` and not to the color layer.

**Check:** the duck's head and body shells are cream and its beak and soles are orange. In the Layer panel, `my_duck_colors.usda` holds the changes and the duck file is unchanged.

```{figure} images/04-duck-colours.jpg
:alt: Two close-ups of the duck standing on the play mat. On the left, before the color layer, every part is the same white. On the right, after the supplied duck_colors.usda, the head and body shells are cream, the beak and soles are orange, the eye ring is yellow, and the frame and servos are dark gray.

Before and after applying the supplied color layer. The supplied layer also colors the frame, servos, and eye ring; the steps above add the cream shells, orange beak, and orange soles.
```

If the shell is still white after step 9, check **Strength**. The default binding from **Create > Materials** is **Weaker than Descendants**, so the duck's original material takes priority. If the Property panel does not show **Materials on selected models**, you probably selected a mesh inside an instance. Instead, select its parent prim, marked with the instance icon.

## Scatter the Toys

We'll use a script to scatter toys instead of placing them one at a time. It creates a separate layer and keeps the toys away from the furniture and the path between the duck, ball, and person.

1. In a terminal, `cd ~/microduck/authoring` and run [`scatter_toys.py`](../../course-files/authoring/scatter_toys.py):

   ```{code-block} bash
   :class: copy-code run-code

   python3 scatter_toys.py --seed 7 --count 16 --out ~/microduck/authoring/milestones/my_toys.usda
   ```

2. Right-click `World` and choose **Add > Reference**.
3. Pick `my_toys.usda`.
4. Rename the new prim `Toys`.

The same seed always reproduces the same toy layout. In the Synthetic Data module, we'll change the seed to generate different arrangements.

Each toy has an Xform prim that stores its placement and `class: toy` label. Its actual asset is referenced under a child named `Asset`, preserving the asset's original transform. This matters for the teddy bear, whose original scale is 0.01. Removing that scale would recreate the problem from [Wrong Units](01-traditional-assets.md#wrong-units).

**Check:** 16 toys under `/World/Toys`, `Toy00_BlockBlue` to `Toy15_ToyTruck`, none on the play mat. With seed 7 your file matches the supplied [`toys_layout.usda`](../../course-files/authoring/milestones/toys_layout.usda).

![The playroom seen from straight above. The pastel play mat sits in the middle with the duck and the person on it, the blue patterned rug at the top left, and the bins, chairs, table and shelf along the walls. The 16 toys, small blocks, marbles, teddy bears, a truck and a cube, lie scattered on the gray floor around the mat and the rug, none on the mat.](images/04-toys-topdown.jpg)

## Play the Playroom

Now we'll test the assembled scene. After 2 seconds of simulation, the ball should rest at z = 0.06 m, each toy should remain within 2 cm of its starting position, and nothing should fall through the floor. We won't evaluate the duck's balance yet: it needs its walking policy to stand, and that policy runs in the next module.

1. Choose **Window > Script Editor**, then its **File > Open**.
2. Open [`~/microduck/authoring/check_playroom.py`](../../course-files/authoring/check_playroom.py).
3. Click **Run**. The script plays 2 s, checks the prims in the contract, the ball and every toy, and stops.

**Check:** the last line reads `PLAYROOM CHECK: PASS`. Save the playroom.

The script reports 16 toys but only 13 rigid bodies. That's expected: the teddy bears and water gun do not have rigid-body physics.

![The Script Editor's output after running check_playroom.py on the playroom. The log reads PASS prims present; toys under /World/Toys: 16 (13 with a rigid body); PASS ball at (0.500, −0.000, 0.060), expected z 0.060; PASS all toys settled within 2 cm. The final line, PLAYROOM CHECK: PASS, is boxed.](images/04-check-playroom-pass.png)

## Falling Floor

The SimReady floor comes configured as a dynamic rigid body with a mass of about 25 tonnes. If we use it unchanged, gravity pulls the floor down when we press **Play**, along with everything resting on it. `authoring-04-start.usda` already prevents this by enabling **Kinematic Enabled**. A kinematic body stays where it is placed unless something explicitly moves it; gravity and collisions do not shift it.

The starter scene also lowers the floor by 0.10 m, placing its top surface at z = 0. To see why the kinematic setting matters, try this in your saved playroom:

1. Select the floor's body, `/World/Floor/Geometry/floor_01_obj_00`.
2. In its **Rigid Body** section, untick **Kinematic Enabled**.
3. Press **Play**. Everything falls together, which points at what everything stands on. The floor's **Rigid Body** settings show a body that isn't kinematic, and it falls under gravity like any prop.
4. Press **Stop**.
5. Tick **Kinematic Enabled** again.
6. Save. The fix lives in our scene, not in the asset's file.

![The Stage panel with Floor, Geometry and floor_01_obj_00 expanded; floor_01_obj_00 is selected and boxed as 1. In the Property panel's Rigid Body section, the Kinematic Enabled checkbox is ticked and boxed as 2.](images/04-floor-kinematic.png){w=575px}

## Practice

### Check Your Understanding

What would break if you renamed `/World/Ball120` to `/World/MyBall`? How would you rename it safely?

:::{dropdown} Answer

Anything that looks for the ball at `/World/Ball120` would stop finding it. That includes the `ball_game` node that resets the ball, the kick tests, and the data scripts. To rename it safely, update every reference to the path and rerun the relevant checks. A simpler option is to keep the path and change the asset it references.

:::

All the assets passed alone, but a toy shoots across the room on Play. What do you look at first?

:::{dropdown} Answer

Check the toy's starting position first. It might overlap the collider of a bin, wall, another toy, or the floor. PhysX strongly separates overlapping bodies on the first step. Show collider outlines and inspect the toy's initial pose before changing its mass or material.

:::

## Key Takeaways

- Keep appearance changes in a scene layer rather than editing the source asset. Bind materials to instance prims using **Stronger than Descendants**.
- Assemble the scene from references to validated assets, then test them together. Objects that work alone can still interfere when combined.
- Treat prim paths as an interface for later modules. If you change one, update every script that uses it.

## Go Further

- Add a second person who walks into the duck's path, using people simulation in Isaac Sim.
