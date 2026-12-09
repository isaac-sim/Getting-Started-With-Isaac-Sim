---
pager-prev: 00-before-you-start
pager-next: 01b-testing-props
---

# Traditional Assets

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

In the finished playroom, a ball sits at the duck's feet. Now imagine replacing it with a visual-only asset and pressing **Play**. The ball stays suspended, and the duck's foot passes through it. What do we need to add before the duck can kick it?

:::{dropdown} Answer

It needs a rigid body so external forces can move it, a collider so other objects can hit it, a mass, and a physics material that controls contact with the floor. Semantic labels help the camera's detector, but they aren't required for the kick.

:::

```{figure} images/01a-ball-at-duck-feet.jpg
:alt: The finished playroom from the duck's-eye camera: the Microduck in the foreground with the blue ball at its feet, a person standing behind them in front of an alphabet poster, storage crates along the wall, a floor lamp and chair on the right, and toys scattered on the play mat.
:width: 100%

The ball we'll author in this lesson, resting in front of the duck in the finished playroom.
```

The ball is the first object the duck needs to interact with, so we'll build it first. We'll build a ball for Microduck to play with. To do so, we'll use basic USD primitives and add properties necessary for proper simulation behavior. We'll also set up the floor's physics material.

## What You Need for This Lesson

The starting stage, `~/microduck/authoring/milestones/authoring-01-start.usda`. It holds the playroom floor, walls and play mat with a physics scene, referenced from our servers, so you need a network connection.

## The Props Profile

A SimReady **profile** is a named, versioned checklist of asset requirements. SimReady classifies the ball as a **prop**, so we'll use the **Props** profile. Another common SimReady profile is the Robot profile. See the [Building and Importing Robots in Isaac Sim](../building-and-importing-robots-in-isaac-sim/index.md) section for more details.

The Props profile checks several groups of requirements. This table explains each group and what might go wrong if the ball doesn't meet it:

| Group | What the asset needs | What goes wrong without it |
| --- | --- | --- |
| Units and axes | Meters per unit of 1 and Z as the up axis | The ball looks the wrong size on the camera, or lies on its side, and mass and contact are computed for that wrong size |
| Hierarchy | One root prim, set as the default prim, with the asset at the origin | Another stage can't tell what to bring in when it references the file |
| Geometry | Meshes with valid extents, normals, and topology | Rendering and collision fail or give odd results |
| Rigid body | A rigid body with a collider and a mass | The ball hangs in the air, falls through the floor, or lets the duck's foot pass through it |
| Physics material | A physics material bound to every collider | The engine falls back to default friction and bounce values, so the ball may slide and bounce unlike the real one |
| Grasp | A **grasp vector**, a line in the asset that marks where a gripper can hold it | Grasp planners have no hint where to hold the ball |

:::{note}
Because the duck doesn't grasp objects, a missing grasp vector won't affect this exercise. Not every validation warning is relevant to every simulation: focus on the requirements that matter for the behavior you're testing.
:::

## Starting Points

You can create a prop from an existing USD file, a primitive shape, or a ready-made SimReady asset. We'll use a primitive for the ball. For the other toys, we'll use assets from SimReady Central and Isaac Sim.

Before building our ball, let's inspect a finished prop. Open the SimReady plastic basket, `storage_basket_plastic_a01`, and locate its physics properties in the **Property** panel.

1. Choose **File > Open**.
2. Paste the URL `https://huggingface.co/datasets/nvidia/simready-assets/resolve/a72e6a76d53501cbf5a719910a674eb2c1f6f161/storage_basket_plastic_a01/simready_usd/sm_storage_basket_plastic_a01_01.usd`.
3. Open it.
4. Select `/RootNode` and find the **Variants** section in the **Property** panel.
5. Set **PhysX** to **Enabled**. The basket ships its physics in a PhysX variant, so the properties appear only once we enable it.

   ![The SimReady plastic basket open in Isaac Sim, blue with orange collider outlines. In the Stage panel the RootNode (defaultPrim) row is boxed and numbered 1. In the Property panel's Variants section, the PhysX row is boxed and numbered 2, with its dropdown set to Enabled; MuJoCo above it reads Disabled.](images/01-basket-physx-variant.png)

6. Find each item in the **Property** panel. This is the checklist we'll build for the ball:
   - Rigid bodies: `/RootNode/Geometry/basketPlastic_01_obj_00` and the four `wall_0N_obj_00` prims, joined by hinge joints under `/RootNode/Joints` (the walls fold flat).
   - Colliders and mass on each part's mesh: SDF colliders, with 0.27 kg for the base and 0.1 kg for each wall.
   - Physics material: `physics_mat_m_opaque__plastic__blue_a01` (friction 0.4, restitution 0.4).
   - Labels on `/RootNode`: `wikidata_class` basket, `wikidata_qcode` Q201097.

**Check:** list which of the five (rigid body, collider, mass, physics material, label) the basket has. It has all five.

## Make the Ball File

We'll give the ball its own USD file so other scenes can reference it. It will have a single root prim. Because this is the first asset we're building, we'll walk through the setup in detail.

1. Choose **File > New** to create a fresh stage. It starts with two root prims, `World` and `Environment`. Starting fresh ensures the file contains only the ball, with nothing left over from another scene.
2. Choose **Create > Xform**. The new prim appears under `World`. An Xform is an empty transform prim that we can use to organize the ball's geometry and physics under one parent.
3. Rename it `ball`.
4. Choose **Edit > Unparent** to move it to the root of the stage, giving it the path `/ball`.

   ![A new, empty stage with World and Environment in the Stage panel. The cursor opens the Create menu, holds on Xform and clicks it; a new Xform row appears under World. The cursor double-clicks the row and types ball, then opens the Edit menu, holds on Unparent and clicks it. The ball row moves out from under World to the root of the Stage tree, beside World and Environment, and the Property panel's Prim Path reads /ball.](videos/01-make-ball-root.mp4)

5. Select `World`, right-click it, and choose **Delete**. Repeat for `Environment`. Make sure to select each row before right-clicking. Right-clicking alone doesn't change the selection, so **Delete** could remove something else.

   We remove both because they belong to a scene, not to the ball asset. An asset needs its own root, `ball`, as its default prim. `World` and `Environment` are more relevant for scenes that aggregate many assets. In USD, `/World` is simply a convention for organizing a scene under one parent. It has no special meaning. Since this file contains only the ball, we don't need it. Any scene that uses the ball will provide its own `World` and environment.
6. Next, right-click `ball` and choose **Set as Default Prim**.

   The **default prim** tells USD which prim to load when another stage references this file without specifying a prim path. We set it to `ball` so that referencing the file brings in the ball asset.
7. Right-click it again and choose **Set Kind > component**.

   Setting the kind to **component** tells USD that `ball` is a complete, self-contained model, rather than just a group of parts.

   ![The right-click menu on the ball row in the Stage panel. Set as Default Prim is boxed and numbered 1. Lower down, Set Kind is boxed and numbered 2, and in its submenu Component is boxed and numbered 3.](images/01-set-default-prim.png){w=575px}

8. With `ball` selected, choose **Create > Shape > Sphere**. It lands under `ball` as `/ball/Sphere`. Set its **Radius** to 0.06 (12 cm diameter). Keeping the geometry under the root means everything we attach to `ball` travels with the asset.

9. Choose **File > Save As**.
10. Save the file as `~/microduck/authoring/assets/ball/ball.usda`. Type the full path, because Isaac Sim's file picker doesn't expand `~`. This file is the asset that other scenes will reference.

**Check:** the root prim is the default prim and the only root prim.

## Units and Up Axis

We set the ball's diameter to 0.12, but that value only makes sense if the stage uses the right units. A file authored in centimeters reads 12 as 12 m unless the stage converts it, and in a centimeter file 0.12 is 1.2 mm. The up axis has the same problem, since a Y-up file arrives lying on its side. Both settings live in the layer metadata, and Props checks them.

Incorrect units or axes can make a toy appear 100 times too large, sideways, or partly below the floor. Its physics will then use that incorrect geometry. We'll see this happen to the teddy bear in [Faults to Try](#wrong-units).

1. In the **Layer** panel, select the root layer of `ball.usda`.
2. In the **Property** panel, scroll past **Audio Settings** to **Layer Metadata**. **World Axis** reads **Z** and **Meters Per Unit** reads **1.0**. We check these before adding physics, because every mass and contact value we set later assumes meters and a Z-up stage.

   ![The Layer panel with Root Layer (Authoring Layer) selected and boxed as 1. Below it, the Property panel shows the layer's path ending in assets/ball/ball.usda, and in the Layer Metadata section World Axis reads Z and Meters Per Unit reads 1.0, both boxed and numbered 2.](images/01-layer-metadata.png){w=575px}

**Check:** both values read as expected.

## Root at the Origin

The ball's root and center are both at the origin, with no scaling. To rest on a floor at z = 0, the ball's center must therefore be at z = its radius. Some library assets instead place the origin at the bottom; we'll see examples in [Testing Props](01b-testing-props.md).

1. Select `ball` and read its transform in the **Property** panel. **Translate** is (0, 0, 0), **Orient** is (0, 0, 0) and **Scale** is (1, 1, 1). A root with no offset puts the ball exactly where a referencing scene places it.

   ![The Stage panel with the ball (defaultPrim) row selected and boxed. In the Property panel's Transform section, one box surrounds Translate (0, 0, 0), Orient (0, 0, 0) and Scale (1, 1, 1).](images/01-ball-root-transform.png){w=575px}

2. Open **Window > Script Editor**.
3. Run this snippet to read the bounding box. It measures the geometry in world space, which confirms the ball is the size we meant and sits centered on the root:

   ```{code-block} python
   :class: copy-code

   import omni.usd
   from pxr import UsdGeom
   stage = omni.usd.get_context().get_stage()
   print(UsdGeom.BBoxCache(0, ["default"]).ComputeWorldBound(stage.GetPrimAtPath("/ball")).ComputeAlignedRange().GetSize())
   ```

It prints:

```{code-block} text
:class: terminal-output

(0.12, 0.12, 0.12)
```

**Check:** the transform values match and the bounding box is 0.12 m on each axis.

## Rigid Body and Collider

Now that the asset is structured correctly, let's make it respond to gravity and collisions.

1. Keep `~/microduck/authoring/assets/ball/ball.usda` open.
2. Select `ball` (click the row first, because a right-click alone doesn't select it), then right-click it and choose **Add > Physics > Rigid Body with Colliders Preset**. The rigid body lets gravity and contacts move the ball, and the collider gives the engine a shape to hit things with. We put the rigid body on the root so the whole asset moves as one body.

   ![ball.usda open with a gray sphere in the viewport. The cursor clicks the ball row in the Stage panel, right-clicks it, and moves through Add and then Physics to Rigid Body with Colliders Preset, holding on each item before it clicks. The sphere then gets a green collider outline and the Property panel scrolls down to the new Rigid Body and Rigid Body (PhysX) sections on ball.](videos/01-rigid-body-preset.mp4)

The preset adds the rigid body to `ball` and the collider to `Sphere`. Because this is a sphere, its collider matches the geometry exactly. More complex mesh toys typically need collision approximations, such as a convex hull or signed distance field (SDF).

**Check:** With the Viewport eye menu > **Show By Type > Physics > Colliders > Selected** on and `Sphere` selected, the collider outline matches the ball.

![The blue ball in the viewport with Sphere selected. A green collider outline traces the sphere's silhouette and two great circles over its surface, following the ball's shape exactly.](images/01-ball-collider-outline.png)

## Mass and Inertia

If we don't specify a mass, PhysX calculates one from the collider volume using a default density of 1000 kg/m³. For our ball that comes to about 0.9 kg, roughly the weight of a full water bottle. That's far too heavy for a toy, so we set the mass ourselves.

1. Right-click `ball` and choose **Add > Physics > Mass**, because the preset doesn't add a **Mass** section. With a **Mass** on the prim, the engine uses our value instead of the default density estimate.
2. Set **Mass** to 0.044 kg.

The 44 g value is an estimate, not a measurement. The duck's training ball is 70 mm across and weighs 15 g, so we scale it by surface area: (60/35)² × 15 g ≈ 44 g. If you have a real ball, weigh it.

This toy ball is hollow, so we use the moment of inertia of a thin spherical shell: (2/3) m r². A solid ball uses (2/5) m r². At the same mass and radius, the hollow ball is harder to spin up.

3. Set **Diagonal Inertia** to (1.056e-4, 1.056e-4, 1.056e-4) kg·m², which is (2/3) × 0.044 × 0.06².

   ![The Property panel's Mass section for ball. The Mass field reads 0.044 and is boxed. Diagonal Inertia reads 0.00011 on X, Y and Z and is boxed. Density, Center of Mass and Principal Axes read Autocomputed.](images/01-mass-section.png){w=575px}

**Check:** The **Mass** section shows 0.044 and the diagonal inertia 1.056e-4 on each axis (the field rounds it to 0.00011). After **Play** and **Pause**, **Utilities > Physics Debugger** > **Mass Information** reads the same mass for `ball`.

## Physics Materials

A rigid body and collider make the ball move, but they don't make it behave like a soft toy. With the default contact properties, a light kick can send it across the room, and a drop can make it bounce too high. We'll add a physics material to tune those contacts.

1. Right-click `ball` and choose **Create > Physics > Physics Material**.
2. Tick **Rigid Body Material** and choose **Ok**. The material holds the friction and restitution values the engine reads at contacts. We pick the rigid body type because the ball is a rigid body.

   ![ball.usda with a rigid body on ball. The cursor clicks the ball row, right-clicks it and moves through Create and then Physics to Physics Material, holding on each item before it clicks. A small dialog opens over the viewport listing Rigid Body Material, Deformable Material, Surface Deformable Material and PBD Particle Material. The cursor ticks Rigid Body Material and clicks Ok, the dialog closes and a PhysicsMaterial row appears under ball in the Stage panel.](videos/01-physics-material-create.mp4)

3. Rename the material `ball_plastic`. SimReady recommends lowercase, underscore-separated material names that say what the material represents, so a reader can tell what it is without opening it.

   ![The cursor double-clicks the PhysicsMaterial row under ball, types ball_plastic and presses Enter. The row and the Property panel's name field both read ball_plastic, with its Rigid Body Material fields below.](videos/01-physics-material-rename.mp4)

4. Set static and dynamic friction to 0.5 and restitution to 0.6. Ctrl+click a slider to type a value.

We take the friction from the duck's training ball. The restitution lets a dropped ball bounce a little, but far less than that.

In Isaac Sim 6.2, the **Physics materials on selected models** picker creates a visual binding rather than the physics binding we need. We'll bind the material to the collider with a short script instead, because the engine applies friction and restitution only through a physics binding on the collider.

4. In **Window > Script Editor**, run this script:

   ```{code-block} python
   :class: copy-code

   import omni.usd
   from omni.physx.scripts import physicsUtils
   stage = omni.usd.get_context().get_stage()
   physicsUtils.add_physics_material_to_prim(stage, stage.GetPrimAtPath("/ball/Sphere"), "/ball/ball_plastic")
   ```

A real ball stops on a rug because the ball and the rug deform as it rolls. PhysX doesn't model rolling resistance for rigid bodies, and contact friction alone won't stop a sphere that rolls without slipping. So we add rigid-body damping as a stand-in, tuned so a 1.5 m/s push rolls the ball about 1.8 m.

5. In the **Rigid Body (PhysX)** section, set **Linear Damping** and **Angular Damping** to 0.5 (per second).

   ![The Property panel's Rigid Body (PhysX) section for ball. Linear Damping and Angular Damping both read 0.5 and are boxed together. Below them are Max Linear Velocity, Max Angular Velocity and Sleep Threshold, and further down the Mass section reads 0.044.](images/01-ball-damping.png){w=575px}

6. Save `ball.usda`.

You can compare your file with the reference `~/microduck/authoring/reference/ball.usda`. The reference also has a blue display material, which is why the ball is blue in our pictures. Yours renders gray, and that's fine.

Next, give the floor its own physics material. The floor's material sets the friction the duck and ball feel, so the roll test below needs one. We name it `playroom_floor`: lowercase and underscore-separated like `ball_plastic`, following the [SimReady naming conventions](https://docs.omniverse.nvidia.com/simready/latest/simready-asset-creation/modeling-best-practices.html), which ask for lowercase_with_underscores names that describe the thing in plain words. It has friction 1.0, which is inside the range the duck's walking policy was trained on, and restitution 0.05.

1. Open `~/microduck/authoring/milestones/authoring-01-start.usda`.
2. Create `playroom_floor` the same way under `/World/Looks`, with friction 1.0 and restitution 0.05.
3. Bind it to the floor's collider with this script:

   ```{code-block} python
   :class: copy-code

   import omni.usd
   from omni.physx.scripts import physicsUtils
   stage = omni.usd.get_context().get_stage()
   physicsUtils.add_physics_material_to_prim(stage, stage.GetPrimAtPath("/World/Floor/Geometry/floor_01_obj_00"), "/World/Looks/playroom_floor")
   ```

4. Right-click `World`, choose **Add > Reference** and select your `ball.usda`. Referencing the file, rather than copying the ball, tests that the asset works the way other scenes will use it. The new prim is `/World/ball` (rename it to `ball` if it isn't, because the next script uses that path).
5. Set its **Translate** to (−2.5, 0, 0.06).
6. In **Window > Script Editor**, give the ball a push before **Play**. A fixed starting speed makes the distance rolled depend only on the materials and damping:

   ```{code-block} python
   :class: copy-code

   import omni.usd
   from pxr import UsdPhysics
   stage = omni.usd.get_context().get_stage()
   UsdPhysics.RigidBodyAPI(stage.GetPrimAtPath("/World/ball")).GetVelocityAttr().Set((1.5, 0, 0))
   ```

7. Press **Play**.
8. When the ball has stopped, press **Pause**.
9. Select `ball` and read its **Translate** X. The distance rolled is that X plus 2.5.

**Check:** Pushed at 1.5 m/s, the ball rolls about 1.8 m and stops. Without damping it rolls to the wall.

![Looking down the playroom lane from behind its start: an orange raw sphere on the left and the blue authored ball on the right sit side by side on the gray floor. Both are pushed forward at the same speed. The blue ball slows steadily and stops short of the play mat, about 1.8 m from its start. The orange sphere keeps rolling across the whole mat and comes to rest against the far wall, about 5.4 m away.](videos/01c-raw-vs-authored-roll.mp4)

## Semantic Label

We add `class: ball` and `wikidata_qcode: Q18545` to the root prim. These labels don't affect physics. A toy without them will still move and collide normally. But they matter when generating training data. Synthetic-data tools use the class label to identify which objects to annotate. Without it, the ball won't be labeled in the generated images, so the detector won't learn to recognize it from those examples. We give every type of ball the same ball class.

A semantic label applies to all descendants of the prim that carries it. On the root they cover any geometry added later and travel with the asset into every scene that references it, while on one mesh they'd cover only that mesh.

1. Select `ball`, not `Sphere`, and choose **Tools > Replicator > Semantics Schema Editor**. The label then sits on the root.
2. In **New Semantic Instance**, type `class` and press Enter. In **New Semantic Labels**, type `ball`. Choose **Add Entry On All Selected Prims**.

   ![The Semantics Schema Editor with ball (defaultPrim) selected in the Stage panel above. New Semantic Instance holds class (1), New Semantic Labels holds ball (2), and the Add Entry On All Selected Prims button is boxed (3). Below, the /ball entries list class: ball and wikidata_qcode: Q18545.](images/01-semantics-editor.png){w=575px}

3. Add a second entry the same way: instance `wikidata_qcode`, label `Q18545`, which is Wikidata's code for a ball. The label check looks for this entry.
4. Save the file.

**Check:** The Semantics Schema Editor lists `class: ball` and `wikidata_qcode: Q18545` on `ball`.

## Common Issues

### A Prop Without Physics

Let's deliberately disable the ball's physics in the playroom scene from the push test and see what happens.

1. Press **Stop**.
2. Select `ball`.
3. In the **Rigid Body** section, untick **Rigid Body Enabled**. This shows that the rigid body is what makes the ball move.
4. Run the push script again and press **Play**. The ball doesn't move.
5. Press **Stop**.
6. Tick **Rigid Body Enabled** again.

When a prop misbehaves, we check in this order:

1. Does it move at all? That's the rigid body.
2. Does it rest on the floor or sink? That's the collider.
3. Does it weigh what it should? That's the mass.

Not every asset includes the same physics setup. It depends on what specifications the asset author held when building the asset. The toy truck already has a rigid body, collider, and mass. The teddy bear has only a mass, and the Rubik's cube has no physics properties. Inspect each asset before adding it to a scene. SimReady makes this easy, allowing simulation engineers to programmatically spot what data may be missing.

### Wrong Units

Open the supplied `~/microduck/authoring/reference/teddy_wrong_size.usda`. It places our teddy bear on the floor, and the bear is about a hundred times too big.

![A giant teddy bear sits on the floor grid, about 25 m tall, beside the finished playroom, which looks like a small white box next to its foot. Labels read: teddy_wrong_size.usda: the bear is about 25 m tall; bear moved off to one side so the 6 m playroom shows.](images/01-teddy-wrong-size.jpg)

If an asset looks too large, too small, or incorrectly oriented, check its bounding box, units, up axis, and origin, in that order.

1. Size: the bear's bounding box is about 25 m across when it should be about 25 cm.
2. Units: the bear's own file (`teddy_bear.usd`) is in centimeters (meters per unit 0.01) and carries a 0.01 **Scale** on its root, `/Bear`, to convert.

`teddy_wrong_size.usda` authored its own transform order (translate, rotate) on the prim that references the bear. That replaced the bear's order, so the 0.01 scale no longer applies. The bear's collider then becomes about 25 m across, and in a full playroom every toy falls through the floor.

Fix the problem in a prim you own rather than editing the vendor's file. One option is to put the asset reference on a child prim, as the playroom's toy layer does with `TeddyBear/Asset`, and apply translation and rotation to the parent. Alternatively, restore **Scale** (0.01, 0.01, 0.01) in your transform order.

Both approaches keep your adjustments in your own file, leaving the vendor's asset unchanged. That lets you update to a newer version of their asset without losing your work, and you can see exactly what you changed.

### Floating Ball

A ball resting on a floor at z = 0 should sit at its radius, so any difference points at a collider. The vendor's floor keeps its colliders 8 mm off its surface, which floats a 6 cm ball at z = 0.068. Our `authoring-01-start.usda` floor already sets that offset to 0.

**Predict:** after the push test, with the simulation paused, what does the ball's **Translate** Z read?

1. Select `ball` and read its **Translate** Z.
2. Select `/World/Floor/Geometry/floor_01_obj_00/floor_01_mesh_00`.
3. Type `Rest Offset` in the Property panel's search field.

**Check:** the ball rests at z = 0.06, and **Rest Offset** reads 0. The floor is a reference to `floor_playroom.usda`, which holds the fix, so we keep the vendor's file unchanged.

## Practice

### Classify the Playroom

For each of these three playroom objects, identify which physics properties, if any, it still needs before the duck can interact with it: the play mat (`/World/Room/Rug` in `authoring-01-start.usda`), a toy bin (SimReady `crate_red_a01`, which you can open with **File > Open** from `https://huggingface.co/datasets/nvidia/simready-assets/resolve/a72e6a76d53501cbf5a719910a674eb2c1f6f161/crate_red_a01/simready_usd/sm_crate_red_a01_01.usd`), and the Rubik's cube (`https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/6.2/Isaac/Props/Rubiks_Cube/rubiks_cube.usd`). You pass when each item has the right missing items and one sentence on why.

:::{dropdown} Reference solution

- **Play mat** (`/World/Room/Rug`): visual only, on purpose. It lies flat on the floor, and the floor's material sets the friction the duck and ball feel, so it needs nothing.
- **Toy bin** (SimReady `crate_red_a01`, placed as `/World/Room/BinRed` in [Assembling the Playroom](04-assembling-the-playroom.md)): ships with a rigid body, colliders, a mass, a physics material and labels. In the playroom it only needs the scene to place it.
- **Rubik's cube** (Isaac Sim 6.2 `rubiks_cube.usd`): ships with no physics. To be kicked or bumped it needs a rigid body, a collider (a box approximation is enough), a mass of about 0.09 kg, and a physics material. It also needs a `toy` label for the detector.

:::

### A Slick Floor

Create another floor material, `floor_slick`, with friction 0.4 and restitution 0.05. Then measure how far the ball rolls from the same 1.5 m/s push on each floor. You pass when you've recorded both distances and written one sentence on why they differ or don't.

:::{dropdown} Reference solution

Create `floor_slick` under `/World/Looks` beside `playroom_floor`, bind it to `/World/Floor/Geometry/floor_01_obj_00`, push the ball as in the **Check** above, and read the ball's X after it stops (**Pause** first). The two distances come out almost the same, about 1.8 m on each. A ball that rolls without slipping doesn't slide on the floor, so the floor's sliding friction barely touches it, and the damping sets how far it goes. Friction still applies to the duck's feet, which do slide, and to a kicked ball that skids before it starts to roll.

Bind `playroom_floor` again when you're done. The later milestones keep `floor_slick` unbound beside it.

:::

### Check Your Understanding

An asset from a Y-up tool appears sideways in your Z-up scene. Do you rotate the prim in the scene or fix the asset file, and why?

:::{dropdown} Answer

Correct the orientation once in an asset file you own. Reference the vendor asset from a child prim and rotate that child 90° around X. Every scene that uses your corrected asset will then inherit the proper orientation.

:::

Suppose the ball were heavier, with the same damping and material. Would it roll further, less far, or the same distance from the same push speed? Why?

:::{dropdown} Answer

It should roll about the same distance. Damping slows a ball by the same fraction of its speed each second, whatever its mass. Real rolling resistance grows with weight, but our stand-in doesn't. A heavier ball does change what happens when the duck's foot hits it, because the same kick gives it less speed.

:::

## Key Takeaways

- A prop needs a rigid body, a collider, a mass and a physics material before it behaves, and a label before a detector can find it. Read a vendor file's physics before using it, because two files from the same library can ship in different states.
- Check meters per unit, up axis and origin before trusting a file's size, and put your changes on a root prim you own with the vendor file referenced under it, so a vendor update doesn't wipe your work.
- Write down where each physics value came from, so the next person knows which numbers are measured and which are estimates worth replacing.
- When a prop rests at the wrong height, measure it against its size and check both colliders before changing the prop.

## Go Further

- Browse SimReady Central and note which packages ship with a PhysX variant.
- Read about layer metadata and `metersPerUnit` in the OpenUSD docs.
- Read the PhysX material and rigid-body damping attributes in the Isaac Sim docs.
- Ask a frontier coding agent to generate a SimReady asset that meets a profile, giving it the Props requirements from [The Props Profile](#the-props-profile) plus the size and mass you want. Then validate the file by path as in [Testing Props](01b-testing-props.md) and drop-test it, because the validator's report and the drop test are the verdict, not the agent's claim that the file is ready.

:::{toctree}
:hidden:

01b-testing-props
:::
