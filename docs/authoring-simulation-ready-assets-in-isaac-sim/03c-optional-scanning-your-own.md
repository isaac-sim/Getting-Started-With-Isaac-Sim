---
pager-prev: 03-reconstructed-assets
pager-next: 03d-optional-loading-a-nurec-room
---

# Scanning Your Own

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

Here, we'll put the ideas from [Reconstructed Assets](03-reconstructed-assets.md) into practice by capturing real objects or spaces and turning them into assets. The three independent activities are ordered by the equipment they require. Choose whichever suits your setup. Processing can take minutes or hours, depending on your GPU.

## What You Need

**Photos to an agent**

- **Capture:** A phone camera, plus a ruler and a kitchen scale.
- **Computer:** The Isaac Sim setup you already have.
- **Software:** An AI coding agent connected to Isaac Sim, as in [Setting Up the Agent and Isaac Sim](../building-and-importing-robots-in-isaac-sim/04b1-setting-up-the-agent-and-isaac-sim.md), with [our agent skills](https://github.com/NVIDIA/skills) installed, plus Node.js for the `npx` installer. The skill's optional automatic material and physics step also needs Docker, the NVIDIA Container Toolkit and an API key from the model provider your agent uses.

**Scan a toy**

- **Capture:** A calibrated stereo camera.
- **Computer:** Docker and an NVIDIA GPU with 24 GB of memory, 32 GB of RAM and 100 GB of free disk.
- **Software:** [NVIDIA 3D Object Reconstruction](https://github.com/NVIDIA/3DObjectReconstruction).

**Scan your room**

- **Capture:** A phone camera.
- **Computer:** An NVIDIA GPU.
- **Software:** [COLMAP](https://colmap.github.io/) and [3DGUT](https://github.com/nv-tlabs/3dgrut).

```{figure} images/03c-three-activities.svg
:alt: Three rows, each running left to right from what we capture, to the tool, to what we get, to the checks before it goes in the playroom. Photos to an Agent: phone photos from all around, plus a ruler and a kitchen scale for size and mass; an AI coding agent with our agent skills, connected to Isaac Sim; a SimReady prop file built by the agent from the photos; we validate it by path with the Props profile, drop it on the floor so it lands within 1 cm of its measured height, and compare it with our photos. Scan a Toy: left and right image pairs from a calibrated stereo camera circling the toy; NVIDIA 3D Object Reconstruction, which needs Docker and a GPU with 24 GB; a textured mesh we can export to USD; we scale it to the measured size, then do physics, label, validation and the drop test as in Traditional Assets. Scan Your Room: a slow phone loop around the room at several heights and angles; COLMAP finds the camera positions and 3DGUT trains the splats; a Gaussian-splat scene in USD, visual only, with no collision; we line its floor up with the playroom's, add no collision, check in Viewport 2 that the backdrop sits behind the play mat, and check that on Play the ball rests at z = 0.06.
:width: 100%

You can complete any one activity without doing the others. Before adding an asset to the playroom, run the appropriate checks.
```

## Photos to an Agent

This activity uses the third approach introduced in [Reconstructed Assets](03-reconstructed-assets.md#photos-and-a-frontier-model): an AI agent builds a 3D asset from photos of a real object. Results vary with the model and prompt. Since photos don't reveal every property, we'll give the agent two measurements it can trust: size and mass. Then we'll validate the asset and run the same drop test used for the ball.

1. Choose a soft ball or small toy the duck could push, roughly 5–20 cm across.
2. Take at least a dozen photos from different sides and heights, using a plain background. Copy the photos into a new folder named for the object, such as `~/microduck/authoring/photos/toy/`.
3. Measure its widest dimension in millimeters and its mass in grams.
4. Install the skill from the folder where you start your agent:

   ```{code-block} bash
   :class: copy-code run-code

   npx skills add nvidia/skills --skill omniverse-cad-to-simready
   ```

5. When it asks which agents to install for, choose yours. Despite its name, the skill handles the full SimReady conversion. The prompt below tells it to start from your photos.
6. Check that `~/microduck/authoring/milestones/authoring-01b-start.usda` is there. The agent needs it for the drop test.
7. Give the agent the prompt below, filling in the three lines at the top with your object's name, size, and mass. Let the agent find the `wikidata_qcode` and verify its choice on wikidata.org.

   ```text
   Object: <name, as in the photo folder>
   Size: <widest dimension> mm
   Mass: <mass> g

   I took photos of this real toy from several angles. They're in the folder named for the
   Object under ~/microduck/authoring/photos/.

   In the running Isaac Sim, build a 3D asset of this toy from the photos and make it a
   SimReady prop. Use the CAD-to-SimReady skill
   (https://github.com/NVIDIA/skills/tree/main/skills/omniverse-cad-to-simready) and the SimReady
   Foundation (https://github.com/nvidia/simready-foundation) for the requirements and validation.

   Save it as <Object>.usda in a folder of that name under ~/microduck/authoring/assets/, with
   one root prim, set as the default prim, in meters with Z up. Scale it so its widest size matches my Size. Give it
   one rigid body, a collider that follows its shape, a physics material, a mass of my Mass, and
   the semantic labels class "ball" (or "toy") and a matching wikidata_qcode.

   Then validate it by file path against the SimReady Props profile, and drop it 0.5 m onto the
   floor of ~/microduck/authoring/milestones/authoring-01b-start.usda in a separate test stage that you
   don't save into the asset.

   Report every validation row that isn't a pass, the drop-test result, and every value you
   estimated instead of reading from my photos or measurements. Don't disable a check to make it pass.
   ```

When the agent finishes, validate the saved asset by path using the Props profile. Compare its report with the four accepted failures for the ball in [Validate by Path](01b-testing-props.md#validate-by-path). Then run the drop test on the playroom floor. The toy should come to rest at the height predicted by its measured size, within 1 cm of that measurement.

Finally, compare the rendered toy with your photos from matching angles. Pay particular attention to the values the agent marked as estimates: those weren't established by your photos or measurements.

## Scan a Toy

This activity requires a calibrated stereo camera, such as a ZED or RealSense, or two identical cameras mounted on a rigid bar. NVIDIA 3D Object Reconstruction takes a sequence of left- and right-camera image pairs. It also needs calibration data, including the lens parameters and the distance between the cameras (the baseline). That baseline determines the mesh's real-world scale, so inaccurate calibration can give the toy the wrong dimensions.

Choose a matte toy with a visible pattern or texture. Shiny, featureless surfaces make depth estimation difficult. A fabric ball or printed foam ball is usually a better choice than glossy plastic.

While capturing:

- Move slowly around the toy, or rotate it, keeping about 60–80% overlap between consecutive views.
- Use even lighting and avoid harsh shadows and reflections.
- Keep images sharp and free of motion blur.

The repository's README covers hardware requirements and setup. Its Jupyter notebook walks through the process, from image pairs to a textured mesh that you can export to USD. The project reports sub-millimeter accuracy for objects 10–50 cm across. Smaller toys may fall outside that range, so check the reconstructed dimensions against your measurements.

Next, prepare the mesh as described in [Finishing a Scanned Mesh](03-reconstructed-assets.md#finishing-a-scanned-mesh). Scale it to the measured size, then use [Traditional Assets](01-traditional-assets.md) to add physics and labels, validate it, and run the drop test.

## Scan Your Room

The duck's head camera sees the surroundings as well as the play mat. Our simulated playroom has plain walls, but a NuRec reconstruction can replace that simple background with a view of your real room. This helps the camera images resemble what the duck might see outside simulation. A NuRec scene uses Gaussian splats: it changes the appearance of the environment but has no collision surfaces. Objects can't rest on or bump into it.

We'll use the workflow in the NVIDIA blog post [Reconstruct a Scene in NVIDIA Isaac Sim Using Only a Smartphone](https://developer.nvidia.com/blog/reconstruct-a-scene-in-nvidia-isaac-sim-using-only-a-smartphone/). The process has three stages:

1. **Photograph the space.** Walk slowly around the room, taking photos from several heights and angles.
2. **Recover the camera positions with COLMAP.** COLMAP matches features across photos to estimate each camera position and build a sparse point cloud. Start with its Automatic Reconstruction mode. In its options, set the camera model to **PINHOLE** or **SIMPLE_PINHOLE**, which 3DGUT expects.
3. **Train the splats with 3DGUT.** 3DGUT uses the photos and COLMAP camera positions to create a dense Gaussian-splat scene, which it exports as a `.usdz` file. The blog post provides the commands for each stage.

As with the toy scan, use consistent light, avoid blur, and aim for about 60% overlap between photos. For a room scan, also:

- Lock focus, exposure, and white balance so the images remain consistent.
- Save photos as JPEG rather than HEIC so COLMAP can read them.

Clear the floor where the play mat will go before taking photos. Anything left there becomes part of the reconstruction. For example, a real ball would remain visible in the backdrop next to the simulated ball and could confuse the detector.

### Add the Backdrop

Add the backdrop after completing [Assembling the Playroom](04-assembling-the-playroom.md), or start from its finished milestone, `~/microduck/authoring/milestones/authoring-04-end.usda`.

Launch Isaac Sim from a terminal with the splat-rendering settings from the Prerequisites section of the [NuRec page](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/assets/usd_assets_nurec.html):

```{code-block} bash
:class: copy-code run-code

./isaac-sim.sh --/renderer/multiGpu/enabled=false --/rtx/spg/enabled=true \
  --/omni/rtx/nre/compositing/disableNuRecPostProcessings=true \
  --/rtx/rtpt/gaussian/skipTonemapping/enabled=false --enable omni.rtx.spg
```

Open `~/microduck/authoring/milestones/playroom.usda` (or `authoring-04-end.usda`), choose **File > Save As** and save it beside it as `playroom_backdrop.usda`. Then right-click `World`, choose **Add > Reference** and select the exported `.usdz`. Do not open the `.usdz` as the root stage, because references added to it will fail to load.

Keep the backdrop in this separate copy so the original playroom remains unchanged.

The reconstruction may not align with the playroom when first loaded. Exporting centers and scales the scene near the origin, but doesn't guarantee that the floor is at z = 0. Select the referenced prim and adjust its position, rotation, and scale until its floor matches the playroom floor and its walls sit outside the playroom. You can judge the alignment by eye in the viewport.

If the playroom's walls block the backdrop, hide them (`/World/Room/WallBack`, `WallLeft`, `WallRight` and `WallFront`). Turn off their visibility with the eye icons, but leave the prims active. Hidden walls still have collision, so they can stop a hard kick.

![The playroom in the viewport with its four walls hidden, so the floor, mat, toys, furniture and person stand in the open on the grid. In the Stage panel, under Room, the rows WallBack, WallRight, WallLeft and WallFront are grayed out with their eye icons off, boxed together; the rows stay active.](images/03c-hide-walls.jpg)

Do not add collision to the reconstructed scene. The playroom's existing floor handles physics; the splats only change what the cameras see. An object placed where there is only backdrop will fall through because no physical surface supports it.

**Check:** in Viewport 2 through the head camera, the backdrop sits behind the play mat, and on **Play** the ball, `Ball120`, still rests on the floor at z = 0.06, its radius.

## Key Takeaways

- Give the agent measured size and mass, then validate its asset and perform the standard drop test.
- Calibrate the stereo camera carefully and use a ruler to verify the reconstructed toy's scale.
- Capture a room with overlapping, consistent photos, and lock exposure and white balance.
- Place the NuRec backdrop in a copy of the playroom, align it visually, and leave collision to the original playroom geometry.
