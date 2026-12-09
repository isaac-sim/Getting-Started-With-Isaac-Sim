---
pager-prev: 07-from-detections-to-the-ball-game
pager-next: 09-conclusion
---

# Choosing a Generation Technique

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

Suppose we need three new types of training data:

- Images of a real living room with real furniture.
- Head-camera images captured throughout an entire walk, with the motion blur and changing viewpoint a moving duck sees.
- Images of our playroom at dusk.

Each calls for a different approach. In this lesson, we choose a generation technique for each need and see why restyling images can break their labels.

**Predict:** Which generation technique would you use for each?

:::{dropdown} Answer

- **Real living room:** NuRec, which reconstructs a real environment from photos or video.
- **Entire walk:** Replicator, using a scripted camera path to capture the duck's changing viewpoint.
- **Playroom at dusk:** Start by adjusting the lighting in Replicator. If the results need to look more realistic, use Cosmos to restyle the rendered frames.

Each approach has limitations, particularly when it comes to preserving accurate labels. We'll compare those trade-offs below.
:::

## Three Techniques

We have three main options for generating data: Replicator, Cosmos, and NuRec. They solve different problems.

**Replicator** generates labeled images from scenes in Isaac Sim. It can randomize object positions, materials, lighting, and camera viewpoints while maintaining accurate ground-truth labels. It's the technique we've used throughout this module.

![A short loop of Replicator output from Isaac Sim: a pile of colorful labeled objects tumbles through the frame while the background, lighting, and camera angle change from shot to shot.](videos/08-replicator-randomization.mp4)
% Source: https://docs.isaacsim.omniverse.nvidia.com/6.2.0/replicator_tutorials/tutorial_replicator_object_based_sdg.html

**Cosmos** is a family of world foundation models that can generate and transform visual content. We're interested in Cosmos Transfer, which turns a rendered clip and a text prompt into a differently styled clip, for example one that looks more realistic.

Cosmos Transfer takes a source video, a text prompt, and control videos containing information such as edges, depth, segmentation, or blurred color. It uses these inputs to generate a video that follows the original scene's structure while changing its appearance.

The important limitation is that the generated video may not preserve every object exactly. Small or fast-moving objects can shift, change shape, or disappear, leaving their original labels inaccurate.

![Cosmos Transfer examples. Each row shows the control inputs on the left (segmentation, depth, blurred color, and edges, plus a text prompt) and the generated realistic video of two robot hands at a wooden cabinet on the right.](videos/08-cosmos-transfer-controls.mp4)
% Source: https://github.com/nvidia-cosmos/cosmos-transfer1 (README, Example Model Behavior)

**NuRec** takes a different approach. It reconstructs a real environment from photos or video and represents it as a 3D Gaussian scene that can be rendered in Isaac Sim.

This lets us bring the appearance of a real room into simulation without building every piece of furniture by hand.

![A NuRec reconstruction of a real warehouse rendered in Isaac Sim. The camera moves through aisles of purple crates and cardboard boxes, with a mobile robot ahead.](videos/08-nurec-reconstruction.mp4)
% Source: https://docs.isaacsim.omniverse.nvidia.com/6.2.0/assets/usd_assets_nurec.html

However, NuRec's Gaussian splats, a cloud of small colored blobs that renders like a photo, are visual representations. They don't provide per-object labels or collision geometry on their own. We need separate geometry for physics and labeled USD assets for objects we want the detector to recognize.

![Three cards. Replicator changes layout, materials, lighting and camera, and its labels are exact. Cosmos Transfer changes appearance and keeps labels only where objects stay put. NuRec brings in a real background but gives no labels for the room](images/08-three-techniques.png)

When choosing a technique, consider two questions:

1. **What is missing from the data?** Do we need different layouts, more realistic appearances, or geometry captured from a real environment?
2. **What happens to the labels?** Will they remain accurate, or will we need to inspect and correct them?

## Fill the Decision Table

Let's apply those questions to our three data needs.

1. Choose a generation technique for each scenario.
2. Explain why you chose it.
3. Identify one limitation or trade-off.

**Check:** Compare your choices with the table below. You may have chosen a different technique, and that's fine, provided you've accounted for its limitations, especially those affecting label accuracy.

:::{dropdown} Answer

| Need | Technique | Why | Catch |
|---|---|---|---|
| Real living room with real furniture | NuRec | Reconstructs the room's appearance from photos or video. | The reconstructed room has no per-object labels or collision geometry. Balls and people must still be added as labeled USD assets. |
| Head-camera images throughout a walk | Replicator with a scripted camera path | Captures changing camera viewpoints while keeping labels accurate. | We must create the camera path ourselves. The accuracy of the head height and walking motion depends on the script. |
| Playroom at dusk | Replicator lighting first, then Cosmos if needed | Replicator can simulate dim, warm lighting. Cosmos can make the results look more realistic. | Cosmos may shift or remove small objects, and it can invent new room content or recolor objects, so we need to verify that labels and class colors still match. |

:::

## Labels Through a Restyle

Suppose we use Cosmos to make our playroom look like it's being lit by the warm, dim light of dusk.

The result might look convincing, but there's another question to answer: **Do the original bounding boxes still match the objects in the new images?**

This matters most for small objects, such as the ball.

At 640×360, the size we render and detect at, a ball smaller than 16 pixels across might shift a few pixels, blur into the floor, or disappear entirely during restyling. The original annotation, however, would still mark its previous location.

If we train or evaluate a detector using those unchanged labels, we may be measuring it against objects that have moved or are no longer visible.

We can investigate this in two steps.

1. **Inspect the bounding boxes visually.** Use `overlay.py` from [Your First Dataset of the Ball](02-your-first-dataset-of-the-ball.md#read-box-sizes) to draw the original boxes on the restyled frames. Place the restyled images in a copy of the original run folder, keeping their original filenames. Pay particular attention to balls smaller than 16 pixels.

2. **Compare detector performance.** Run `evaluate.py` on the restyled dataset, just as you would for a test set, and compare the results with the original frames. Look closely at recall for balls smaller than 16 pixels. A drop in recall can indicate that the restyling has changed their appearance or position. Inspect the affected frames to determine whether the labels are still valid.

### Why a Few Pixels Matter

Intersection over union (IoU) measures how closely two boxes overlap:

```{math}
\text{IoU} = \frac{\text{Area of intersection}}{\text{Area of union}}
```

In other words, it's the area shared by the two boxes divided by the total area they cover together.

Consider a ball whose bounding box is 15 × 15 pixels. These shifts are an illustration, not measurements from a restyle.

If the ball moves horizontally by just 3 pixels relative to its label, the overlap drops to an IoU of about 0.67.

Move it 5 pixels, and the IoU falls to 0.50, right at the threshold used to count a detection as a hit.

![A 15 by 15 px ball from a held-out frame, enlarged, shown three times with its red label box. In the middle the same box is moved 3 px and overlaps the label at IoU 0.67; on the right it's moved 5 px and the IoU falls to 0.50, the edge of a hit](images/08-small-ball-box.jpg)

For a small ball, even a minor change in position can make a substantial difference to the IoU score.

That's why we can't assume labels remain accurate simply because a restyled image looks realistic.

## Practice

### Check Your Understanding

You've imported a NuRec room into Isaac Sim. The room looks realistic, but the balls appear to rest at the wrong height on the floor.

**Why does this happen, and how would you fix it?**

:::{dropdown} Answer

NuRec's Gaussian splats provide the visual appearance of the room, but they don't act as collision geometry.

The sample scene includes an invisible proxy mesh, a rough collision surface that may not align precisely with the visible floor.

To fix the problem:

1. Disable collision on the proxy mesh.
2. Add a ground plane at the origin and move the room so its scanned floor lines up with the plane.
3. Use that ground plane as the only collision surface for the floor.

Keep the balls and person as separate USD assets so they can interact with the scene and receive labels through the usual pipeline.

:::

## Key Takeaways

- **Choose the technique based on what your data needs.** Use Replicator for controlled variation and accurate labels, Cosmos for more realistic appearances, and NuRec for environments reconstructed from the real world.
- **Don't assume labels survive image transformations.** Whenever a technique changes an image's appearance or object positions, check that the original annotations are still accurate.

## Go Further

If you'd like to explore these techniques further, the last pages cover Cosmos and NuRec. The Cosmos exercise uses the duck and needs a GPU with about 80 GB of memory. The NuRec page is a short note with links. See [Cosmos: New Appearance From the Same Labels](O3-cosmos-new-appearance-from-the-same-labels.md) and [Related: NuRec Rooms](O2-nurec-in-a-data-run.md).

For additional details, see the official documentation:

- [Isaac Sim 6.2: Cosmos with Replicator](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/replicator_tutorials/tutorial_replicator_cosmos.html)
- [NuRec Assets](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/assets/usd_assets_nurec.html)
