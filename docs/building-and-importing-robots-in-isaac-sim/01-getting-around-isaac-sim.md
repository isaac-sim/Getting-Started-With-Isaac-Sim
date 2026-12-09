# Getting Around Isaac Sim

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

By the end, we'll be able to navigate the Isaac Sim window and identify what a prim needs before physics can move it.

## Start Isaac Sim

This module uses Isaac Sim 6.2. If it isn't installed yet, open the dropdown below.

::::{dropdown} Install Isaac Sim 6.2
These steps cover Ubuntu on an x86_64 PC. Isaac Sim 6.2 needs an NVIDIA RTX GPU and a recent driver. The minimum spec is:

- Ubuntu 22.04 or 24.04
- GeForce RTX 4080 or better, with 16 GB of VRAM
- NVIDIA driver 595.58.03
- 32 GB of RAM and a 50 GB SSD

GPUs without RT cores, such as the A100 and H100, don't work. Isaac Sim also needs an internet connection to load its assets.

1. Download the Isaac Sim 6.2 standalone package for Linux (x86_64), [isaac-sim-standalone-6.2.0-linux-x86_64.zip](https://downloads.isaacsim.nvidia.com/isaac-sim-standalone-6.2.0-linux-x86_64.zip).
2. Save it in your `~/Downloads` folder.

3. Create an `isaacsim` folder in your home directory:

   ```{code-block} bash
   :class: copy-code run-code

   mkdir ~/isaacsim
   ```

4. Unzip the package into that folder:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/Downloads
   unzip "isaac-sim-standalone-6.2.0-linux-x86_64.zip" -d ~/isaacsim
   ```

5. Run the post-install script once from the Isaac Sim folder. It links the extension examples that the tutorials use:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/isaacsim
   ./post_install.sh
   ```

Isaac Sim is now installed. The steps below start it for the first time. To check your PC against the requirements, run `./isaac-sim.compatibility_check.sh` from the same folder.
::::

1. Open a terminal in your Isaac Sim folder, for example:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/isaacsim
   ```

2. Start the app:

   ```{code-block} bash
   :class: copy-code run-code

   ./isaac-sim.sh
   ```

The first launch builds a shader cache and can take several minutes. Later launches are faster.

## Find Your Way Around

The window is made of panels we can resize and rearrange. We'll use three of them here. The **Viewport** shows the scene, the **Stage** panel lists what's in it, and the **Property** panel shows the settings of whatever we select.

![The Isaac Sim window on a new stage. Green labels mark the Viewport in the center, the Stage panel at the top right, the Property panel below it, and the Play button on the left toolbar. The Stage panel lists World (defaultPrim) and Environment.](images/01-isaac-sim-window.png)

## Add Your First Prim

We'll start by putting something in the scene.

1. Choose **Create > Mesh > Cube**. A 1 m cube appears on the grid.

   ![Create > Mesh > Cube adds a cube to the empty stage, and the Stage panel gains a Cube row.](videos/01-add-a-cube.mp4)

Isaac Sim describes everything in a scene with **OpenUSD** (Universal Scene Description). The scene is a **stage**, and each item on it is a **prim**. We just added one.

2. In the **Stage** panel, find `Cube` under `World`. Click it to select it.

The Stage panel draws the stage as a tree. `World` is the parent and `Cube` is its child. A prim's **path** names it by listing every parent from the top down, so the cube is `/World/Cube`. Scripts point at prims by path.

3. Look at the **Type** column. `World` is an **Xform** and `Cube` is a **Mesh**.

An xform is a prim that only holds a transform, which makes it a container for other prims. Most items in the **Create** menu add a new prim under `World`.

4. Hover over the Viewport and press **F** to frame the cube.
5. Hold the right mouse button and use W, A, S, D to fly around the cube.
6. Scroll to zoom.

**Check:** `/World/Cube` is in the **Stage** panel, and the cube fills the Viewport.

## Read a Prim's Properties

With `Cube` still selected, the **Property** panel shows its settings.

![The Property panel for /World/Cube. Prim Path reads /World/Cube, and the Transform section lists Translate 0, 0, 0.5, Orient 0, 0, 0 and Scale 1, 1, 1. The Stage panel above shows Cube as a Mesh under World.](images/01-cube-property-panel.png)

1. Find the **Transform** section. It lists the cube's **Translate**, **Orient**, and **Scale**. **Translate** Z is 0.5, so the cube's center sits 0.5 m above the grid.
2. Set **Translate** X to `2`. The cube slides 2 m along X.
3. Set **Translate** X back to `0`.

A **transform** places a prim in the scene. Isaac Sim measures in meters, and Z is up, as the axis marker in the corner of the Viewport shows.

4. Scroll down in the **Property** panel.
5. Expand **Raw USD Properties**. Every row there is an **attribute**, a named value stored on the prim.

The transform values above are attributes too. Physics arrives the same way: in a few steps, the cube's Property panel gains new settings.

**Check:** the cube is back at the origin, and the Property panel lists its attributes.

## Add Gravity

A cube can't fall until the stage has gravity. A **physics scene** holds the settings for the whole simulation, such as gravity.

1. Choose **Create > Physics > Physics Scene**. This adds `/World/PhysicsScene`.
2. Select `/World/PhysicsScene` and look at its gravity. **Gravity Direction** is (0, 0, -1) and **Gravity Magnitude** is 9.81, so gravity pulls toward -Z.

![Create > Physics > Physics Scene adds /World/PhysicsScene. Its Property panel shows Gravity Direction (0, 0, -1) and Gravity Magnitude 9.81.](videos/01-add-gravity.mp4)

**Check:** the stage has a `PhysicsScene` prim with gravity of 9.81 toward -Z.

## Press Play

Now we'll run the simulation.

1. Press **Play**, the button on the toolbar at the left edge of the Viewport. Nothing moves.
2. Press **Stop**.

![Pressing Play leaves the cube still. Then Stop.](videos/01-play-nothing-moves.mp4)

While the simulation runs, Play turns into **Pause**, and a **Stop** button appears below it. Pause freezes the run, and Stop returns every prim to where it started.

The cube stayed still because it's only a visual mesh. The physics engine ignores a prim that has no physics settings.

## Make the Cube a Rigid Body

Physics in Isaac Sim is a handful of settings added to a prim. Two of them make our cube behave like an object.

1. In the **Stage** panel, right-click `Cube` and choose **Add > Physics > Rigid Body with Colliders Preset**.

   ![Right-click Cube, then Add > Physics > Rigid Body with Colliders Preset. The Property panel gains a Physics section with Rigid Body and Collider groups.](videos/01-make-rigid-body.mp4)

A **rigid body** is a prim the physics engine moves under forces. A **collider** is the shape it uses for contact. The preset adds both.

2. Look at the **Property** panel. Its **Physics** section now has a **Rigid Body** group and a **Collider** group.
3. Open the eye icon at the top of the Viewport.
4. Choose **Show By Type > Physics > Colliders > Selected**. With the cube selected, a green outline shows its collider.

   ![The eye menu's Show By Type > Physics > Colliders > Selected outlines the selected cube's collider in green.](videos/01-show-collider.mp4)

What we see is the visual mesh, and what other objects bump into is the collider. This preset uses a convex hull of the mesh, the smallest convex shape that wraps it.

5. Press **Play**. The cube falls, and keeps falling, because there's nothing under it. Press **Stop**, and the cube returns to where it started.

   ![On Play the cube falls out of view through the empty space below it. Stop puts it back.](videos/01-rigid-body-falls.mp4)

**Check:** the cube falls on **Play** and returns to its start on **Stop**.

## Add a Ground

A falling cube needs something to land on.

1. Choose **Create > Physics > Ground Plane**. This adds `/World/GroundPlane`.

   ![Create > Physics > Ground Plane adds a GroundPlane prim, and its Property panel opens.](videos/01-add-ground.mp4)

2. Expand it in the **Stage** panel to see its children.

`CollisionMesh` is only the visible square, 50 m across. The collider is `CollisionPlane`, which extends forever.

3. Select the cube.
4. Set its **Translate** Z to `1`. The cube now starts 1 m up.
5. Press **Play**. The cube falls and comes to rest on the ground, with its center at 0.5 m. Press **Stop**.

   ![With the cube selected, Translate Z is set to 1. On Play the cube falls onto the ground and rests there.](videos/01-ground-and-rest.mp4)

6. Choose **File > Save**.
7. Create the `microduck/robot-import` folder in your home folder if it isn't there yet. The rest of the module keeps its files there.
8. Save your scene as `~/microduck/robot-import/first_scene.usd`.

Try changing the gravity direction on the physics scene and pressing **Play** to see what happens. Set it back to (0, 0, -1) when you're done.

![The cube resting on the ground plane, selected, with its collider outlined in green.](images/01-cube-on-ground-plane.png)

**Check:** the cube falls and rests on the ground, its center at 0.5 m.

## Practice

### Challenge

Open `~/microduck/robot-import/first_scene.usd` and add a second cube that falls onto the first one and rests on top of it.

**Pass mark:** on **Play**, the first cube rests on the ground with its center at 0.5 m, and the second rests on top of it with its center at 1.5 m.

:::{dropdown} Reference solution
1. Right-click **Cube** in the **Stage** panel and choose **Duplicate**. The copy, `Cube_01`, already has its own rigid body and collider.
2. Set `Cube_01`'s **Translate** to (**0**, **0**, **3**), directly above the first cube.
3. Press **Play**. The first cube lands on the ground, and the second lands on the first. The first cube's center settles at about 0.5 m and the second's at about 1.5 m.
:::

### Check Your Understanding

A robot's foot sinks into the floor, but its joint bends normally. What do we check first?

:::{dropdown} Answer
The link's collider. It may be missing, disabled, or in a collision group that ignores the floor. The joint only governs how the link moves relative to its neighbor. Contact with the floor comes from colliders.
:::

## Key Takeaways

- A prim moves only after it has a rigid body, and it touches things only through a collider.
- The **Stage** panel lists a scene's prims as a tree, and the **Property** panel shows the settings of the one we select.
- A physics scene holds the gravity for the whole simulation, and Z is up in Isaac Sim.
- Every item on the stage is a prim, and its path, such as `/World/Cube`, names it from the top of the tree down.

## Go Further

- Turn on the collider view (**Show By Type > Physics > Colliders > All**) on a mesh more complex than a cube, and compare the convex hull with the shape you see.
- Add a prim from **Create > Shape** or **Create > Xform**, then compare its **Type** in the **Stage** panel with the cube's.
- Add a **Physics > Joint > Revolute Joint** between two bodies in a scratch scene and press **Play** to see the second body swing.
