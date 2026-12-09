---
pager-prev: 04-assembling-the-playroom
---

# Conclusion


```{figure} images/04-playroom-overview.jpg
:alt: The finished playroom from a high corner. The Microduck stands on a square play mat of pastel foam tiles, with the blue 12 cm ball in front of it and a woman standing across the mat. Around them are toy crates along the back wall, a play table with two chairs, a shelf with books and toys, a floor lamp, a window, two posters, an armchair, a blue patterned rug, and toys scattered on the floor.
:width: 100%

The finished playroom.
```

## What We Did

- **Traditional Assets:** We turned a basic USD sphere into a ball that can interact with the scene. We added a rigid body, collider, mass, physics material, damping, and semantic label. We also set up the floor materials, checked the ball with the Props validation profile, and drop-tested it into a basket. Finally, we brought in other ball types from SimReady Central and checked their masses and labels.
- **Sensor Assets:** We created a reusable head camera using its specification, then attached it to the duck by reference. We checked the camera's actual view against its specified field of view.
- **Reconstructed Assets:** We explored the difference between reconstructing individual objects and capturing whole scenes with NuRec. Meshes are useful for objects the duck needs to touch; splat-based scenes are better suited to visual backgrounds. On the [Loading a NuRec Room](03d-optional-loading-a-nurec-room.md) page, we loaded a captured room and tested which geometry supports the duck.
- **Assembling the Playroom:** We brought the floor, room, toys, ball, person, and duck together in `~/microduck/authoring/milestones/playroom.usda`. We preserved the prim paths needed by later modules, then ran the scene to check that everything behaved as expected.

![A slow orbit around the finished playroom after Play has settled. The camera circles from the corner by the toy bins past the person standing at the far end of the colorful play mat, the Microduck on the mat with the balls near it, the blue patterned rug, the chairs and coffee table, and the teddy bears and toys on the floor.](videos/05-playroom-orbit.mp4)

## Module Challenge

Now make something of your own SimReady.

Choose one real object you own, such as a mug, a shoe, a stuffed toy, or a traffic cone. Measure it with a ruler. If you have a kitchen scale, weigh it. Then author it as a prop the way we authored the ball: real size, a rigid body, a collider, a mass, a physics material, and a semantic class. Validate it with the Props profile, then drop it into the playroom and see where it comes to rest.

If you don't have an object in mind, try one of these: a drink can, a coffee mug, or a small box. Each is easy to build from a cylinder or a cube.

To get a shape, pick whichever route suits your object:

- **Build it from primitives.** A cylinder and a box can make a can, a mug, or a book. This needs no download.
- **Scan it.** The [Scanning Your Own](03c-optional-scanning-your-own.md) lesson turns photos into a mesh.
- **Start from an open model.** A free model, such as one from [Poly Haven](https://polyhaven.com/models) (CC0, see its [license](https://polyhaven.com/license)), can stand in for an object you own. Fix its units, origin, and collider yourself.

Save your file as `~/microduck/authoring/assets/<your_object>/<your_object>.usda`, typing the full path because Isaac Sim's file picker doesn't expand `~`. Put its origin at the bottom, so a Translate Z of 0 sits it on the floor.

`~/microduck/authoring/check_asset.py` reads your file and drop-tests it. Open `~/microduck/authoring/milestones/authoring-01b-start.usda`, then open the script in **Window > Script Editor** and set the four values at the top: `ASSET`, `MEASURED_SIZE_M`, `MEASURED_MASS_KG` and `CLASS_NAME`. It prints what it reads and doesn't save anything.

**What a good result shows:**

- **Size:** Each axis of the bounding box is close to what you measured.
- **Units and origin:** Meters per unit reads 1.0, up axis reads Z, the default prim is your root prim, and the lowest point is at z = 0.
- **Mass:** The runtime mass matches your scale. If you didn't weigh it, the number comes from a source you can name.
- **Class:** The root prim carries the `class` label you chose.
- **Validation:** The Props profile shows no failures you can't explain. For each one that remains, you can say in one line why it doesn't apply, as we did for the ball.
- **Drop test:** Dropped from 0.2 m, it settles in a few seconds, doesn't sink into the floor, and rests at the height you expect for its shape.

:::{dropdown} Reference solution: a 12 fl oz soda can

We'll make a US standard soda can, using primitive USD shapes.

1. **Measure.** We'll use the following measurements for the can: 123mm tall, and 66mm across its widest point. The body of the can will be modeled as a cylinder of that size.
2. **Weigh.** We'll estimate that a full can of soda is 384g.
3. **Build.** In **Window > Script Editor**, choose **File > Open**.
4. Pick `~/microduck/authoring/reference/make_soda_can.py` by its full path.
5. Run it. It also runs in any Python with `pxr`. It writes `~/microduck/authoring/assets/soda_can/soda_can.usda` with the origin at the bottom of the can, a `Cylinder` collider, `physics:mass` 0.384, a physics material, and the labels `class` = `can` and `wikidata_qcode` = `Q1121690`.
6. **Check the file.** In `check_asset.py`, the defaults already match the can.
7. Run it with `authoring-01b-start.usda` open.
8. **Validate.** Choose **Window > SimReady Asset Validation**.
9. Set the asset path.
10. Choose **Props** and select **Validate**.
11. Run the `semantic_labels` group in **Window > Asset Validator**.

For the soda can, `check_asset.py` prints something like:

```text
default prim:    /soda_can
meters per unit: 1.0
up axis:         Z
size x:          0.0660 m vs measured 0.0660 m  (-0.0 %)
size y:          0.0660 m vs measured 0.0660 m  (-0.0 %)
size z:          0.1230 m vs measured 0.1230 m  (+0.0 %)
lowest point:    z = 0.0000 m
labels:          class: can, wikidata_qcode: Q1121690
runtime mass:    0.3840 kg vs weighed 0.3840 kg  (+0.0 %)
settled after:   0.23 s
resting height:  z = 0.0000 m vs expected 0.0000 m
tilt from up:    0.0 deg
```

The size and mass lines match because we typed the same numbers into both files. For your own object, they're the real check. The Props profile reports the same failures as the ball. The label rules reported none.

| Requirement | Why it doesn't apply |
| --- | --- |
| `RB.MB.001` | The can is one rigid body, and the check wants at least two parts |
| `GSP.001` | Nothing grasps the can, so there's no grasp vector |
| `VG.MESH.001` | The body is an exact USD `Cylinder`, which makes a better collider than a mesh |
| `ISA.001` (two findings) | We use a one-file asset, without the `payloads/` folder layout |

Two choices here are ours. The friction of 0.4 and restitution of 0.1 are round numbers we assumed for a metal can on a stone floor. Change them and watch what the drop test does. The wikidata class code `Q1121690` is Wikidata's entry for "beverage can". The class name `can` is ours.

To see what the checks catch, break the file on purpose. Remove the mass and move the origin to the can's center. The script then reads a runtime mass of zero and a lowest point below z = 0.

:::

## Ask Your Agent for a Review

If you'd like a second opinion first, give your agent the file and ask it to check the asset against this module's SimReady checks. Paste this, and fill in the brackets:

```text
I made a SimReady prop of a real object for Isaac Sim 6.2. The file is [path to your .usda]. My object is [what it is]. I measured [x, y, z in meters] and it weighs [kg, and where the number came from]. Don't change any file.

Check the asset and report:

1. Units, up axis, default prim, and whether the root prim's lowest point is at z = 0.
2. Bounding box size against my measurements, per axis.
3. A rigid body on the root, a collider, a mass near my weight, and a physics material bound for physics.
4. A semantic class label on the root, and whether it matches [your class].
5. The Props validation profile result, with a one-line reason for each failure that doesn't apply to a one-file prop.
6. Where it should rest after a 0.2 m drop onto a flat floor, and what would make it tip.

Say which values you read from the file and which you assumed.
```

## Key Takeaways

- **Each type of asset needs different preparation.** A mesh from a library or scan needs physics properties and a semantic label. A scanned object also needs to be scaled to its real-world dimensions. A sensor needs settings taken from its specification.
- **We make assets simulation-ready by adding what they lack.** A vendor-supplied mass or label might not suit our simulation. We inspect the values Isaac Sim actually uses, and make any necessary overrides on a prim we own.
- **We validate properties, then test behavior.** SimReady validation checks that required properties are present. Running a simulation test, such as dropping a ball or looking through a camera, tells us whether those settings produce the behavior we need.
- **We combine assets into one scene by reference.** We reference the original assets and override properties in our own scene files. Then we run the scene to check that everything behaves as expected.

## Resources

- [SimReady glossary](https://www.nvidia.com/en-us/glossary/simready/) explains what makes an asset simulation-ready and how to get started.
- [SimReady Central](https://huggingface.co/spaces/nvidia/simready-central) is an open library of simulation-ready assets. We used it for the playroom's furniture, toy bins, toys, and additional balls.
- [Asset Validation](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/robot_setup/asset_validation.html) explains SimReady validation in Isaac Sim and links to the requirements for each profile in the SimReady Foundation.
- [Real to Sim Assets](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/assets/usd_assets_real_to_sim_index.html) covers object reconstruction and NuRec workflows for turning real-world captures into simulation assets and scenes.

::::{dropdown} Credits

The playroom includes assets from [SimReady Central](https://huggingface.co/spaces/nvidia/simready-central), hosted in the `nvidia/simready-assets` dataset. These assets are available under the [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/) license. You can use them in your own projects as long as you provide the required attribution.

The table below lists the SimReady Central assets used in this module. We reference the original assets by URL. When we need to change a property, we override it in our own scene files rather than modifying the source asset.

| Asset | Used as |
| --- | --- |
| [`crate_blue_a01`](https://huggingface.co/datasets/nvidia/simready-assets/tree/a72e6a76d53501cbf5a719910a674eb2c1f6f161/crate_blue_a01) | toy bin |
| [`crate_red_a01`](https://huggingface.co/datasets/nvidia/simready-assets/tree/a72e6a76d53501cbf5a719910a674eb2c1f6f161/crate_red_a01) | toy bin |
| [`crate_yellow_a01`](https://huggingface.co/datasets/nvidia/simready-assets/tree/a72e6a76d53501cbf5a719910a674eb2c1f6f161/crate_yellow_a01) | toy bin |
| [`environment_floor_a01`](https://huggingface.co/datasets/nvidia/simready-assets/tree/a72e6a76d53501cbf5a719910a674eb2c1f6f161/environment_floor_a01) | floor |
| [`food_produce_orange_a01`](https://huggingface.co/datasets/nvidia/simready-assets/tree/a72e6a76d53501cbf5a719910a674eb2c1f6f161/food_produce_orange_a01) | distractor (inactive) |
| [`furniture_table_coffee_low_a01`](https://huggingface.co/datasets/nvidia/simready-assets/tree/a72e6a76d53501cbf5a719910a674eb2c1f6f161/furniture_table_coffee_low_a01) | play table |
| [`misc_golfBall_a01`](https://huggingface.co/datasets/nvidia/simready-assets/tree/a72e6a76d53501cbf5a719910a674eb2c1f6f161/misc_golfBall_a01) | golf ball |
| [`misc_toy_pongPaddle_ball_a01`](https://huggingface.co/datasets/nvidia/simready-assets/tree/a72e6a76d53501cbf5a719910a674eb2c1f6f161/misc_toy_pongPaddle_ball_a01) | ping-pong ball |
| [`primitives_block_wood_a01`](https://huggingface.co/datasets/nvidia/simready-assets/tree/a72e6a76d53501cbf5a719910a674eb2c1f6f161/primitives_block_wood_a01) | scattered toy |
| [`sofa_soft_b01`](https://huggingface.co/datasets/nvidia/simready-assets/tree/a72e6a76d53501cbf5a719910a674eb2c1f6f161/sofa_soft_b01) | armchair |
| [`storage_basket_plastic_a01`](https://huggingface.co/datasets/nvidia/simready-assets/tree/a72e6a76d53501cbf5a719910a674eb2c1f6f161/storage_basket_plastic_a01) | drop-test basket |
| [`storage_basket_plastic_mini_a01`](https://huggingface.co/datasets/nvidia/simready-assets/tree/a72e6a76d53501cbf5a719910a674eb2c1f6f161/storage_basket_plastic_mini_a01) | scattered toy |
| [`storage_box_c01`](https://huggingface.co/datasets/nvidia/simready-assets/tree/a72e6a76d53501cbf5a719910a674eb2c1f6f161/storage_box_c01) | toy chest |
| [`toy_marble_a01`](https://huggingface.co/datasets/nvidia/simready-assets/tree/a72e6a76d53501cbf5a719910a674eb2c1f6f161/toy_marble_a01) | scattered toy |
| [`toy_marble_a02`](https://huggingface.co/datasets/nvidia/simready-assets/tree/a72e6a76d53501cbf5a719910a674eb2c1f6f161/toy_marble_a02) | scattered toy |
| [`toy_marble_a03`](https://huggingface.co/datasets/nvidia/simready-assets/tree/a72e6a76d53501cbf5a719910a674eb2c1f6f161/toy_marble_a03) | shelf toy, marble challenge |
| [`toy_marble_a07`](https://huggingface.co/datasets/nvidia/simready-assets/tree/a72e6a76d53501cbf5a719910a674eb2c1f6f161/toy_marble_a07) | shelf toy |
| [`toy_marble_a10`](https://huggingface.co/datasets/nvidia/simready-assets/tree/a72e6a76d53501cbf5a719910a674eb2c1f6f161/toy_marble_a10) | shelf toy |

The person, toy truck, teddy bear, Rubik's cube, colored blocks, shelf, chairs, lamp, rug, books, and water gun come from the Isaac Sim 6.2 asset library. These are covered by the [NVIDIA Isaac Sim Additional Software and Materials License](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/common/licenses-isaac-sim.html), **not** CC BY 4.0.
::::

```{include} ../_snippets/get-help-discord.md
```
