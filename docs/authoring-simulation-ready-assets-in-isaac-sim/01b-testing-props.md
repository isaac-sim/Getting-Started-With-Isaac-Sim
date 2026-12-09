---
pager-prev: 01-traditional-assets
pager-next: 02-sensor-assets
---

# Testing Props

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

A ball that works in one scene may fail in another. It might have no default prim, or its collider might behave badly inside a container. We also want the duck to play with balls of different sizes, including those from the SimReady library. Before using any of these assets, we need to check both how they are configured and how they behave in simulation.

If we accept every failure reported by the validator, does that guarantee the ball will land in the toy basket and stay there?

:::{dropdown} Answer

No. Validation checks whether required properties are present and correctly defined. A simulation test tells us whether those properties produce the behavior we want.

:::

![A close view of the blue SimReady plastic basket on the play mat, with the blue ball held half a meter above it. Play starts: the ball drops into the basket, bounces up twice, smaller each time, and settles on the basket's floor inside its walls within a second; the basket doesn't move.](videos/01d-ball-drops-into-basket.mp4)

## What You Need for This Lesson

- The ball file you saved in [Traditional Assets](01-traditional-assets.md), `~/microduck/authoring/assets/ball/ball.usda`. You can use the reference `~/microduck/authoring/reference/ball.usda` instead.
- `~/microduck/authoring/milestones/authoring-01b-start.usda` for the drop test and `~/microduck/authoring/milestones/authoring-01b-balls-start.usda` for the extra balls.

## Validate by Path

Validate the saved asset file rather than the open stage. The stage also contains viewport cameras, which would trigger a failure of the single-root-prim rule.

1. Save `ball.usda`.
2. Choose **Window > SimReady Asset Validation**.
3. Under **Asset**, choose **Browse USD…** and select `~/microduck/authoring/assets/ball/ball.usda` (or type the full path, because the picker doesn't expand `~`, and choose **Use Path**).
4. Set **Profile** to **Props**, leave **Version** as it is, and choose **Validate**.

   ![The SimReady Asset Validation window. Under Asset, the path field and the Use Path button are boxed and numbered 1. Profile, set to Props, is boxed and numbered 2, and the large Validate button is boxed and numbered 3.](images/01b-simready-validation-setup.png){w=436px}

5. Tick **Failures only** if it isn't already, so the report lists only the failures. The summary line above it still counts every requirement.

   ![The Isaac Sim Window menu opens and the cursor chooses SimReady Asset Validation, which docks on the left. The cursor clicks the path field, types the ball.usda path and clicks Use Path; the window reads Using asset path, with Profile set to Props. It clicks Validate, and the bar fills to 100% with Pass 33, Fail 4. The cursor ticks Failures only and the list shrinks to four rows: Minimal Editor, Simulate Multi-Body Physics, Simulate Grasp Physics and Isaacsim Composition.](videos/01b-validate-ball-by-path.mp4)

Each report row represents a requirement identified by a code. You should see 33 passes and 4 failures. All four failures are expected for this ball, so none requires a change. `ISA.001` lists two findings in one row:

![The finished Props report for ball.usda. The summary line, boxed, reads Pass: 33, Fail: 4, Warning: 0, Error: 0, Not implemented: 0. A second box surrounds the four failed requirements: VG.MESH.001 under Minimal Editor, RB.MB.001 under Simulate Multi-Body Physics, GSP.001 under Simulate Grasp Physics, and ISA.001 with two findings under Isaacsim Composition.](images/01b-props-report.png){w=780px}

| Requirement | What it says | What to do |
| --- | --- | --- |
| `RB.MB.001` | Needs at least two rigid bodies, a check for multi-part assets. "Found 1, expected at least 2." | Doesn't apply to a one-piece ball |
| `GSP.001` | No grasp vector, a marker for where a gripper holds the asset | Doesn't apply: the duck never grasps |
| `VG.MESH.001` | "Stage does not contain any meshes." Our ball is an exact USD `Sphere`, not a mesh | Accept: an exact sphere is a better collider than a mesh |
| `ISA.001` (two findings) | No `payloads/` folder and no `_base.usd` payload, the folder layout we use for our own assets | Accept: a one-file asset is fine for the course |
| Any other row | For example a missing mass, wrong units or no default prim | Fix it in `ball.usda`, save, validate again |

**Check:** every failure in your report is one of the four above. If a kind finding appears under `ISA.001`, **Set Kind > component** didn't take, so set it again.

## Check the Label

The Props profile does not validate semantic labels. We check those separately with the **Asset Validator**.

1. With `ball.usda` open, choose **Window > Asset Validator**. It opens as a floating window, on its **Rules** view.
2. Choose **Disable All** first.
3. Open the **≡** menu at the top left of the results pane, beside **Search**.
4. Choose **Requirements**.
5. Scroll to **com.nvidia.usd.semantic_labels@1.0.0**.
6. Choose its own **Enable All**.
7. Choose **Analyze**.

   ![The Asset Validator window on its Requirements view. The ≡ menu button at the top of the rule list is boxed and numbered 1. The Enable All button under com.nvidia.usd.semantic_labels@1.0.0 is boxed and numbered 2, with that group's rules ticked and the other groups unticked. Analyze at the bottom is boxed and numbered 3. On the right, the result for ball.usda is boxed: a 100% bar and No issues found.](images/01b-asset-validator-label.png)

**Check:** every rule in the group passes on `ball`. If `wikidata_qcode` is missing, the rule fails with "No wikidata_qcode semantics found on prim, its ancestors or its bound materials". Add it again in the Semantics Schema Editor.

## Drop-Test the Ball

We will use `~/microduck/authoring/milestones/authoring-01b-start.usda`. It has the playroom floor (with `playroom_floor`) and the SimReady plastic basket `storage_basket_plastic_a01` at (1, 0, 0). A finished 12 cm ball, `/World/Ball120`, starts 0.5 m above the basket. The basket makes a useful test because hollow containers are challenging for collision geometry. The duck will also need to interact with toys stored in bins.

1. Open the test scene.
2. To test your own ball instead, deactivate `Ball120`.
3. Right-click `World` and choose **Add > Reference** to your `ball.usda`. The new prim is `/World/ball`.
4. In its **Property** panel, choose **+ Add Transforms** if the Transform section is empty.
5. Set **Translate** to (1, 0, 0.5).
6. Press **Play**, watch, then press **Pause**.

   ![The authoring-01b-start scene is open with the blue ball hanging above the basket. The cursor presses Play, the ball drops into the basket and settles on its floor, and the cursor presses Pause. It then selects Ball120 in the Stage panel, and the Property panel's Translate Z reads 0.07.](videos/01b-drop-test-run.mp4)

The test passes when the ball lands inside the basket and settles on its bottom within about 1 second. It should not bounce out or come to rest on the rim. Start timing when you press **Play**.

**Check:** the ball's center is at about z = 0.07, well below the rim at 0.13 m. The floor is about 1 cm thick and the radius is 6 cm.

To check the ball's final position, pause the simulation, select `Ball120` (or `ball`, if you used your own) and read its **Translate** Z. This value updates as the ball moves because its rigid body is attached to the prim you placed. Other assets, such as the basket, put their rigid body on a child prim. In those cases, the **Translate** on the referenced root may remain unchanged even when the body moves. Inspect the child rigid body or check the result visually instead.

```{figure} images/01d-ball-in-basket.jpg
:alt: The blue ball at rest inside the blue perforated plastic basket on the colorful play mat, sitting on the basket's floor below its rim.

A pass: the ball at rest on the basket's floor, below the rim.
```

4. Stop the simulation.
5. Close the stage without saving, so the test scene stays unchanged for the next test.

## One Class, Many Assets

The duck needs to recognize balls of many sizes, from golf balls to large soft balls. We give all of them the same class label, `ball`. This lets one detector learn to recognize different ball assets as members of the same class. The variation in appearance also makes the training examples more useful.

![A front-on view of the five test balls in a row on the playroom floor, with no duck in the frame. From left to right: the tiny white SimReady ping-pong ball, the white SimReady golf ball, a small yellow 50 mm ball, a blue 120 mm ball and a large green 160 mm ball, each larger than the last.](images/01e-ball-lineup.jpg)

To choose which ball is in play, keep each one as a separate prim under `/World/Balls` and activate only the ball you want to use.

Pay attention to each asset's origin. Our spheres have their origin at the center, while the SimReady balls have theirs at the bottom. For those SimReady assets, a Translate Z of 0 places the ball on the floor. Our spheres instead need a Z value equal to their radius.

## Add the Balls

The starting scene contains the playroom shell, the duck from the Building module, and a 12 cm ball at its feet. `/World/Balls` is an empty group for the additional balls. The starting file's `/World/Looks` contains the materials used in these steps. `BallPlastic` is the ball's physics material, and `BallYellow` and `BallGreen` are for color.

1. Open `~/microduck/authoring/milestones/authoring-01b-balls-start.usda`.
2. Save it as `~/microduck/authoring/milestones/authoring-01b-many-balls.usda`.
3. Right-click `/World/Balls` and choose **Add > Reference**.
4. Paste the golf ball URL below.
   - `https://huggingface.co/datasets/nvidia/simready-assets/resolve/a72e6a76d53501cbf5a719910a674eb2c1f6f161/misc_golfBall_a01/simready_usd/sm_misc_golfBall_a01_01.usd`
   - `https://huggingface.co/datasets/nvidia/simready-assets/resolve/a72e6a76d53501cbf5a719910a674eb2c1f6f161/misc_toy_pongPaddle_ball_a01/simready_usd/sm_misc_toy_pongPaddle_ball_a01_01.usd`
5. Rename the new prim `Golf`.
6. In its **Variants** section, set **PhysX** to **Enabled**.
7. Do the same for the ping-pong ball, using the second URL, and name it `PingPong`. Later steps use both names.

   ![The Stage panel with World, Balls expanded and Golf selected, boxed and numbered 1. In the Property panel's Variants section, PhysX reads Enabled and is boxed and numbered 2; MuJoCo above it reads Disabled.](images/01b-golf-physx-variant.png){w=575px}

8. Add two balls of your own directly in this stage. Select `/World/Balls` and choose **Create > Shape > Sphere**.
9. Rename it `Ball50Yellow`.
10. Give it the rigid-body preset and **Mass** 0.008 kg.
11. Bind `BallPlastic` with the script from Traditional Assets.
12. Set **Radius** to 0.025.
13. Make `Ball160Green` the same way with **Radius** 0.08 and **Mass** 0.078 kg. The masses are scaled from the 12 cm ball by surface area.
14. Bind `BallYellow` and `BallGreen` for color if you like.
15. Add `class: ball` on each ball's top prim (`Golf`, `PingPong`, `Ball50Yellow` and `Ball160Green`) in the Semantics Schema Editor. The vendor balls already carry `wikidata_class` and `wikidata_qcode` labels, which the editor lists, and we add ours beside them.
16. Place the four new balls in a row at X 0.5: `Ball160Green` at Y 0.4, `Ball50Yellow` at Y 0.1, `Golf` at Y −0.25 and `PingPong` at Y −0.4. `Ball120` stays where it is, at Y 0. Set Translate Z to the radius for your two spheres and to 0 for the SimReady balls, whose origin is at the bottom.
17. Deactivate all but one ball.
18. Press **Play**.
19. Press **Stop**. Repeat for each ball.

**Check:** each ball drops onto the floor and stays near where you placed it, without sinking or rolling away. For your spheres, **Translate** Z reads the radius while paused. The SimReady balls keep their rigid body on a child prim, so judge those by eye.

## Faults to Try

### Filled Base

Next, we deliberately break the basket's collider. We switch the base's collider from SDF Mesh to Convex Hull, then repeat the drop test.

**Predict:** You switch the base's collider to Convex Hull. Where will the ball come to rest?

![A close view of the blue basket on the play mat in Isaac Sim, with the base's collider already set up for the test. The cursor opens the Approximation menu on the base mesh and picks Convex Hull. It presses Play, and the ball drops into the basket and stops on top of the base, resting higher than it does on the SDF Mesh collider. The cursor then opens the eye menu, chooses Show By Type > Physics > Colliders > All, and the base's collider shows as a solid green block that fills the tray.](videos/01b-fault-filled-base.mp4)

We watch this clip instead of breaking our own asset. The basket is instanced, so we leave its collider as it is.

:::{dropdown} Answer
The ball comes to rest higher than the z = 0.070 it reaches on the SDF Mesh collider.

A convex hull is the smallest convex shape that wraps a mesh, so it fills every hollow. The base has a dip in it, and the hull fills that dip with solid collider. The ball lands on a block where the tray floor should be.

The collider overlay shows this at once. The visual mesh still looks like a tray, but the green collider outline is a closed block with no hollow in it.

Every prop test should compare the colliders with the visual mesh. The picture can look right while the collider is wrong.

The basket's four walls have separate colliders, so they are unaffected. If the entire basket were a single mesh, a convex hull could also seal the opening with an invisible lid.
:::

In Isaac Sim, one Play plus the collider overlay finds this fault. On the real duck, it would show up only as balls that bounce oddly.

To fix it, we set **Approximation** back to **SDF Mesh** (or **Convex Decomposition**). Keep the vendor's collider settings unless a test reveals a reason to change them.

## Practice

### Wrap and Test the Toy Truck

Create your own USD wrapper for the Isaac Sim toy truck, with a root prim you control. Then validate the asset and test it by dropping it onto the floor. You pass when its lowest point sits at z = 0 and its bounding box reads about 12 × 5.4 × 6.4 cm, within 1 cm.

Every Props failure must either be on the accepted list or have a short explanation. Dropped from 0.2 m onto the playroom floor, the truck should settle on its wheels without sinking or tipping through.

:::{dropdown} Reference solution

1. Choose **File > New**, then repeat the steps from [Make the Ball File](01-traditional-assets.md#make-the-ball-file): make an Xform `toy_truck` at the root, set it as the default prim with kind component, and delete World and Environment.
2. With `toy_truck` selected, right-click and choose **Add > Reference**, then paste `https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/6.2/Isaac/IsaacLab/Objects/ToyTruck/toy_truck.usd`.
3. Print the bounding box with the Script Editor snippet from [Root at the Origin](01-traditional-assets.md#root-at-the-origin), using the path `/toy_truck`. The truck's origin is at its center, so its lowest Z is about −0.032. The reference brings in a child prim, `Aligned`. Choose **+ Add Transforms** on `Aligned`, not on `toy_truck`, and set its **Translate** Z to 0.032.
4. Save the file as `~/microduck/authoring/assets/toy_truck/toy_truck.usda`, reference it into the playroom and check that it rests on the floor on **Play**.
5. Validate `toy_truck.usda` by path with **Props**. The truck adds failures the ball didn't have, because our truck has a rigid body (0.05 kg) and a mesh collider but no physics material and no labels. Add a physics material (friction 0.5 and restitution 0.1, estimates for hard plastic) and bind it to the collider mesh, `toy_truck/Aligned/wanjukache_wanjukache_007`, because the validator looks for the material on the prim that has the collider. Add the labels `class: toy` and `wikidata_qcode: Q116037369` (Wikidata's "play vehicle") on your `toy_truck` root. `VG.MESH.001` passes here because the truck is a mesh. `RB.MB.001`, `GSP.001` and `ISA.001` stay, for the same reasons as the ball. `AA.001` also fails, and `AA.002` shows as a warning: the truck's file loads its textures and MDL materials from our server, which is expected for a wrapped Isaac Sim asset. The truck's file also sets a mass on both the root (0.05 kg) and the mesh. PhysX uses the one on the body, the root, so it simulates at 0.05 kg.
6. Reference the truck into `~/microduck/authoring/milestones/authoring-01b-start.usda` at (0, 0, 0.2) and press **Play**. Its rigid body is inside our file, so judge by eye. The truck lands, rocks, and sits on the floor.

:::

### A Marble

Add another ball from SimReady Central: the marble `toy_marble_a03`. Check its mass and semantic label. Decide whether either needs an override, and support your decision with a real-world reference. You pass when the runtime mass is within 20 % of your reference and the ball carries `class: ball`.

:::{dropdown} Reference solution

1. Reference `https://huggingface.co/datasets/nvidia/simready-assets/resolve/a72e6a76d53501cbf5a719910a674eb2c1f6f161/toy_marble_a03/simready_usd/sm_toy_marble_a03_01.usd` under `/World/Balls`, with the PhysX variant **Enabled**, at Z 0.
2. For a real-world reference, a glass marble 36 mm across is a solid sphere of about 24 cm³. At glass's density of about 2.5 g/cm³ that's about 61 g.
3. Read the runtime mass in **Mass Information** (**Utilities > Physics Debugger**, with the marble's body selected, after **Play** then **Pause**). If it's between about 49 and 73 g, leave it. Otherwise set **Mass** on the marble's body to 0.061.
4. Add `class: ball`. Whether a marble is a ball the duck should chase is a design choice, and for this detector any small sphere it might kick is a ball.

:::

### Check Your Understanding

Suppose the validator passes, but the ball sits on top of a closed box it should fall into. Which check finds the problem?

:::{dropdown} Answer

The drop test finds it. The validator checks that the box has a collider, but it can't tell whether the collider's shape keeps the hollow open. Showing collider outlines explains the result: a convex hull or a box approximation closes the top.

:::

Suppose the detector is trained on five ball types and a new orange ball shows up in a test. Which property of the training set decides whether it's found?

:::{dropdown} Answer

It depends on the variety in the training set: whether the images covered balls like the new one in color, size and distance. All five types share the class `ball`, so the detector learns "round thing" only to the extent the five differ. If none was orange, the new one may be missed.

:::

## Key Takeaways

- Validate the asset, then run a drop test. Validation checks the required properties; simulation checks the resulting behavior.
- For hollow objects, inspect the collider outlines to make sure the interior remains open.
- Use a consistent class label for objects the duck should recognize as the same type, even when they come from different files or vendors.

## Go Further

- The SimReady Foundation lists every Props requirement and its rule ID.
