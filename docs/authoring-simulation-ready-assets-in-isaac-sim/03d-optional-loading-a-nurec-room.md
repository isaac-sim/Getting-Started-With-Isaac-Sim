---
pager-prev: 03c-optional-scanning-your-own
pager-next: 04-assembling-the-playroom
---

# Loading a NuRec Room

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

A NuRec room can look like a real place, but its Gaussian splats only render the scene. They can't support the duck or stop it from falling. For that, we need a surface with collision enabled.

**Predict:** If we load a NuRec room around the duck without adding a ground plane, will the duck stand or fall when we press Play?

:::{dropdown} Answer

At first, it stands. The sample includes an invisible proxy mesh with collision enabled, so the duck can rest on it. The splats themselves have no collision. If we disable the proxy mesh and leave out the ground plane, the duck falls through the world. Adding a ground plane gives it a surface to stand on again.

:::

By the end of this lesson, you'll have loaded a NuRec room, aligned its floor with a ground plane, and tested which surface supports the duck.

## Download the Room

We'll use the Galileo warehouse sample. It's available without access approval and is about 660 MB.

1. Open a terminal.
2. Run `mkdir -p ~/microduck/nurec`.
3. Download the room:

   ```{code-block} bash
   :class: copy-code run-code

   curl -L -o ~/microduck/nurec/particle_sh.usdz https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/6.2/Isaac/Samples/NuRec/Galileo/NRE_26_06/PPISP_ON/particle_sh.usdz
   ```

**Check:** Run `ls -lh ~/microduck/nurec`. You should see `particle_sh.usdz` at about 630M. The file is about 660 MB in decimal units, or 630 MiB as reported by `ls -lh`.

## Start With a Ground Plane

Start with a new stage and add the ground plane before loading the room.

1. Choose **File > New**.
2. Choose **Create > Physics > Physics Scene**.
3. Choose **Create > Physics > Ground Plane**.

![A recording of File > New, then Create > Physics > Physics Scene and Create > Physics > Ground Plane. The Stage panel ends with PhysicsScene and GroundPlane under World.](videos/03d-ui-new-stage-ground-plane.mp4)

**Check:** The Stage panel should show `PhysicsScene` and `GroundPlane` under `World`.

## Add the Duck

We'll add two references to the same `Duck` prim: one for the robot and one for its colors.

1. Right-click **World** and choose **Create > Xform**.
2. Right-click the new Xform and choose **Rename**.
3. Name it `Duck`.
4. Right-click **Duck**, choose **Add > Reference**, and select `~/microduck/robot-import/my_microduck.usda`.

![A recording of creating an Xform named Duck and adding my_microduck.usda as a reference. The duck appears at the origin.](videos/03d-ui-add-duck.mp4)

4. Right-click **Duck** again, choose **Add > Reference**, and select `~/microduck/authoring/milestones/duck_colors.usda`.

![A recording of adding duck_colors.usda as a second reference on Duck.](videos/03d-ui-add-duck-colours.mp4)

**Check:** Expand `Duck` in the Stage panel. You should see `Geometry`, `Looks`, and other child prims. Its `Colourway` variant should be set to `Cream`.

## Add the Room

1. Right-click **World** and choose **Create > Xform**.
2. Name it `NuRec`.
3. Right-click **NuRec**, choose **Add > Reference**, and select `~/microduck/nurec/particle_sh.usdz`.
4. Let the room finish loading.

![A recording of creating an Xform named NuRec and adding particle_sh.usdz as a reference. The viewport fills with the splat scene.](videos/03d-ui-add-nurec-room.mp4)

**Check:** Expand `NuRec`. You should see `rig_trajectories`, `gaussians`, and `mesh`. The warehouse should also appear in the viewport.

## Align the Room With the Ground Plane

The room has its own coordinate origin, so its floor doesn't automatically line up with the ground plane. Moving the room by (-0.25, -2.25) in X and Y brings the scan's floor near (0.25, 2.25) to the world origin.

1. Select **Duck**.
2. Set **Translate Z** to `0.125` to start it just above the floor.
3. Select **NuRec**.
4. Set **Translate X** to `-0.25`.
5. Set **Translate Y** to `-2.25`.
6. Leave Translate Z and Rotate at `0`.

![A recording of setting the duck's Translate Z to 0.125 and the room's Translate X and Y to -0.25 and -2.25.](videos/03d-ui-place-duck-and-room.mp4)

**Check:** The duck should be at the world origin, with the warehouse floor aligned to the ground plane.

## Test What the Duck Stands On

The Gaussian splats make the warehouse visible, but they don't provide collision. This sample also includes an invisible triangle mesh, `NuRec/mesh`, that does. We'll disable that mesh's collision so the duck stands on the ground plane instead. This gives us one predictable floor surface.

1. Select `NuRec/mesh` in the Stage panel.
2. Search for `collision` in the Property panel.
3. In the Collision section, untick **Enabled**.

![A recording of selecting NuRec/mesh, searching the Property panel for collision and unticking Enabled.](videos/03d-ui-mesh-collision-off.mp4)

4. Press **Play** and watch the duck settle. Then press **Stop**.

**Check:** The duck should settle on the floor and remain standing.

The proxy mesh has an uneven surface and a hole near (0, 1). The ground plane avoids both problems, which is why we use it as the duck's floor.

## Save the Stage

Choose **File > Save As**. In the file-type dropdown at the bottom right, select `*.usda`, then save the stage as `~/microduck/authoring/nurec_room.usda`.

Make sure you choose `*.usda`, not the default `*.usd`. The default may save a binary file that you can't open as text.

**Check:** Reopen the file and confirm that the duck, ground plane, and NuRec room are still in place.

## Practice

### Challenge

Set the room's **Translate Z** to `-0.15`, then press **Play**. Where does the duck stand now? Why?

### Check Your Understanding

Why do we disable collision on the proxy mesh rather than on the ground plane?

## Key Takeaways

- Gaussian splats make the room visible but don't provide collision.
- The sample includes an invisible collision mesh that can support the duck when enabled.
- We disable the mesh's collision and use a ground plane instead, giving the duck one consistent floor.
- Shifting the room by (-0.25, -2.25) in X and Y aligns the scanned floor with the ground plane near the chosen point.

## Go Further

- Read the Isaac Sim [NuRec assets page](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/assets/usd_assets_nurec.html).
- Try a different starting position for the duck and compare how it lands when the proxy mesh's collision is enabled.