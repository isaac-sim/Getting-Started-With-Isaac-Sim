---
pager-prev: 04a-urdf-import
pager-next: 04a2-driving-and-testing-your-duck
---

# Import the Duck URDF

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

The course includes a URDF for the Microduck, `~/microduck/robot-import/urdf/microduck.urdf`. In this lesson, we check its meshes, import it into Isaac Sim in one pass, and save the result as our own duck.

![The imported duck in the viewport, gray, with Geometry, Physics, Materials and VisualMaterials in the Stage panel.](videos/04a2-base-type-and-import.mp4)

## What a URDF Holds

URDF is an XML format that describes a robot as links and joints under a single `robot` element. Because most robotics tools can read it, many robots are distributed with a URDF file.

- A **link** is one rigid part, with its mass, inertia, visible meshes (`<visual>`) and collision shapes (`<collision>`).
- A **joint** limits how one link moves relative to another.

The **URDF Importer** turns links into rigid bodies and joints into physics joints with limits and drives. It also adds an **articulation root**. An articulation root tells PhysX to solve a whole chain of bodies and joints together, and every robot we import has one.

Let's read the duck's `neck_pitch` link, section by section.

::::{code-walk} xml
:source: ../../course-files/robot-import/urdf/microduck.urdf
:label: microduck.urdf, lines 232–256

:::{code-step} Name and center of mass
:lines: 232-234
`<link>` names the part. The `<origin>` inside `<inertial>` places the center of mass in the link's frame, in meters.
:::

:::{code-step} Mass and inertia
:lines: 235-237
`mass` is about 0.0057 kg. `inertia` holds six values for the part's resistance to rotation, and the simulator uses them directly.
:::

:::{code-step} Visual meshes
:lines: 238-249
Each `<visual>` points to an `.obj` mesh and places it with its own `<origin>`. These meshes set how the part looks.
:::

:::{code-step} Collision shape
:lines: 250-256
The `<collision>` reuses the `neck_pitch` mesh, but not the small bearing. The URDF lists only the shapes the duck needs for contact.
:::
::::

URDF uses SI units: meters, kilograms, and radians for angles. The duck's −25° hip limit, for example, is written as −0.436.

## Check the Meshes

The URDF names a mesh file for each part but does not contain the shapes. The course files include all 41 of them in `~/microduck/robot-import/urdf/meshes/`, next to the URDF. These meshes are Pollen Robotics' geometry, shared under the Apache 2.0 license. The `LICENSE` and `NOTICE` files in the same folder give the terms and say what we changed when we converted them to OBJ.

## Inspect a Joint

1. Open `microduck.urdf` in a text editor.
2. Search for `<joint name="left_hip_yaw"`.

**Check:** its `<limit>` line reads `<limit lower="-0.436332313" upper="0.523598776" effort="0.959999979" velocity="12.8805299"/>`.

Here's what each part of the joint means.

::::{code-walk} xml
:source: ../../course-files/robot-import/urdf/microduck.urdf
:label: microduck.urdf, lines 726–733

:::{code-step} Name and type
:lines: 726
`name` identifies the joint. `type="revolute"` means it rotates around one axis, between two limits.
:::

:::{code-step} Origin
:lines: 727
`<origin>` places the joint relative to its parent link. `xyz` is in meters and `rpy` is in radians.
:::

:::{code-step} Parent, child and axis
:lines: 728-730
The joint connects `trunk_base` to `yaw2roll`. The child rotates around `<axis xyz="0 0 1"/>`, the joint frame's z-axis.
:::

:::{code-step} Limit
:lines: 731
`lower` and `upper` are the −25° and +30° limits in radians. `effort` caps the servo torque at 0.96 N·m. `velocity` is 12.88 rad/s, or 738 deg/s.
:::

:::{code-step} Dynamics
:lines: 732
`damping` resists motion in proportion to speed. `friction` is a constant resisting torque of 0.0048 N·m.
:::

:::{code-step} Calibration
:lines: 733
`<calibration>` records a reference position of 0, the angle the joint treats as its zero.
:::
::::

The velocity limit is the no-load speed of the ROBOTIS XL330-M288 servo. Its [datasheet](https://docs.robotis.com/docs/dxl/model_reference/x_series/xl_series/xl330-m288) gives 123 rpm at 6.0 V, which is 12.88 rad/s. Under load, the real joint moves more slowly.

## Import the Robot

1. Choose **File > Import**.
2. Browse to the `microduck/robot-import/urdf` folder in your home directory and select `microduck.urdf`. The file picker does not expand `~`, so enter the full path.
3. Expand **Import options** on the right.
4. Under **Model**, select the folder button beside **USD Output**, and choose the `microduck/robot-import` folder in your home directory.
5. Under **Colliders**, make sure **Collision From Visuals** and **Allow Self-Collision** are both off.
6. Set **Base Type** to **Mobile**.

![The Select File window with the import options set: 1, USD Output reads /home/…/microduck/robot-import; 2, Collision From Visuals and Allow Self-Collision are both off; 3, Base Type is Mobile; 4, the Import button.](images/04a2-import-options.png)

7. Select **Import**.

**Check:** a new stage opens from `~/microduck/robot-import/microduck/microduck.usda`, and the Stage panel shows `microduck` with `Geometry`, `Physics`, `Materials` and `VisualMaterials`.

8. Select `microduck` in the Stage panel.
9. In the Property panel's **Variants** section, set **Physics** to `physx`.

![The Property panel for /microduck with every section collapsed except Variants. 1, Physics is set to physx.](images/04a1-variants-physx.png)

**Check:** `Physics` lists the 14 joints, from `left_hip_yaw` to `right_ankle`, and `Geometry/trunk_base` carries the articulation root.

![The Stage panel with microduck expanded. Geometry holds trunk_base. 2, Physics lists 14 PhysicsRevolute joints: left_hip_yaw, neck_pitch, right_hip_yaw, left_hip_roll, head_pitch, right_hip_roll, left_hip_pitch, head_yaw, right_hip_pitch, left_knee, head_roll, right_knee, left_ankle and right_ankle.](images/04a1-stage-physics-joints.png)

The URDF already lists the 25 collision shapes the duck needs. **Collision From Visuals** would build extra shapes from all 77 visuals, including the servos and boards inside the shell. **Allow Self-Collision** stays off because overlapping shapes can push each other apart and fight the joint drives. PhysX already ignores links that share a joint, so this only affects other pairs. Turn it on only when a robot's limbs can really hit each other. **Mobile** lets the duck's base move freely, because the default **Source** pins it in place.

The imported duck stores its physics in a variant set named **Physics**. `physx` holds the settings for PhysX, the engine this course uses. Without a selection, the duck has meshes but no bodies or joints.

## See the Colliders

Let's look at the colliders the duck will interact with the environment with.

1. In the viewport, open the eye menu.
2. Choose **Show By Type > Physics > Colliders > All**.

   ![The viewport's eye menu: Show By Type > Physics > Colliders > All. Green convex hulls appear around the duck's head shell, neck, trunk shell, legs and soles, and the camera orbits the duck.](videos/04a1-show-colliders.mp4)

**Check:** green convex hulls outline the head shell, neck, trunk shell, legs and soles. Most of the servos and boards inside the shell have no outline.

Each green hull is one of the URDF's 25 `<collision>` elements, wrapped in a convex hull. These are the outer surfaces that touch the floor when the duck stands or falls over. Eight of the 25 wrap an xl330 servo (two in the neck, six in the legs), so you will see a few small hulls on the legs and neck. The other servos, the boards and the wiring inside the shells have none.

## Save Your Duck

1. Choose **File > Save As**.
2. Save the stage as `~/microduck/robot-import/my_microduck.usda`.

**Check:** the title bar now shows `my_microduck.usda`.

## Practice

### Challenge

Find all `<collision>` tags in `microduck.urdf`, and the link each one belongs to.

**Pass mark:** count all 25 tags, and name the links that hold the shell, the neck and the soles.

:::{dropdown} Reference solution
1. Search the URDF for `<collision`. There are 25 matches.
2. For each, scroll up to the `<link name=…>` it sits in:
   - `trunk_base`: 3, the left and right shells and the power support
   - `neck`: 4, and `neck_pitch` and `yaw_roll_motion`: 1 each
   - `jaw_soft`: 2, the top and bottom head shells
   - `upper_leg_left`, `upper_leg_right`, `leg` and `leg_2`: 3 each, including servo housings
   - `ankle_left` and `ankle_right`: 1 each, the soles

These are the same 25 shapes the green outlines showed in [See the Colliders](#see-the-colliders).
:::

### Check Your Understanding

Suppose a robot arm imports successfully, but you're unsure whether its joint velocity limits are correct. Where should you find the correct values, and what could happen if a limit is too high?

:::{dropdown} Answer
Check the motor or gearbox datasheet for the no-load speed at the operating voltage. If the datasheet gives motor speed, divide by the gear ratio to get joint speed, then convert it to rad/s. A limit that is too high lets planners and simulators command motions the real joint can't make.
:::

## Key Takeaways

- A URDF describes links, joints and limits in SI units. The importer can only bring in what the file holds.
- Keep the colliders the robot needs for contact, and leave **Collision From Visuals** off when the URDF lists them.

## Troubleshooting

:::{dropdown} The importer can't find a mesh
The `urdf/meshes/` folder next to your copy of `microduck.urdf` is missing files. Copy the course files again, as [Get the Course Files](../index.md#get-the-course-files) shows, and check that the folder holds 41 `.obj` files.
:::

:::{dropdown} The duck appears pinned in the air
**Base Type** was left at **Source**. Import again with **Mobile**.
:::

:::{dropdown} The duck is written under `urdf/microduck/`
**USD Output** was left at its default, **Same as Imported Model(Default)**. Import again and choose `~/microduck/robot-import`, because later scripts expect the output there.
:::
