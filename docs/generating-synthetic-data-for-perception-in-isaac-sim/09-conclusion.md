---
pager-prev: 08-choosing-a-generation-technique
pager-next: O3-cosmos-new-appearance-from-the-same-labels
---

# Conclusion

You've now seen how well different detectors perform from the duck's camera, what happens when the playroom conditions change, and how those differences affect the ball game.

Along the way, you've collected results from your own playroom, compared detectors under challenging conditions, and measured how often the duck can complete the game using perception instead of ground truth.

![The Microduck plays the ball game on its own camera in the playroom, with the real detector. At the top right, the head-camera view shows the detector's boxes on the ball and the person. A panel at the right plots the floor positions the duck estimated from those boxes against the true positions, with the ball game's state machine below. The duck walks in, lines up with the blue ball and stands still once the game is done.](videos/sdg-hero.mp4)

## What You Did

Throughout this module, you:

- Tested an off-the-shelf detector using images from the duck's head camera.
- Generated labeled training images with Replicator and verified that the labels stayed consistent across repeated renders.
- Randomized the playroom using realistic ranges, then checked the recorded statistics to confirm the changes.
- Identified gaps in dataset coverage and split the data by layout to keep training and evaluation separate.
- Examined how the course's two detectors were trained, compared their performance under shifted conditions, and traced the fixed-light detector's missed detections to unfamiliar lighting.
- Evaluated the detector the duck runs in your own playroom.
- Converted detection boxes into floor positions and used those estimates to run the ball game.
- Chose a generation technique for new kinds of training data with a decision table.

The Module Challenge puts those skills to work on a new class.

![Six tiles, one for each lesson where you ran something: the off-the-shelf detector's misses, a labeled frame, the randomized playroom, coverage charts, the fixed-light detector's missed balls and the duck playing the ball game on perception](images/09-module-recap.jpg)

## Practice

### Apply What You Learned

Let's think about how we'd adapt this approach to a new environment.

**Try this:** Your duck is moving from the playroom to a garden. What three changes would you make to the randomizer, and which test set would you create first?

:::{dropdown} Example answer

I'd start with three changes to the randomizer:

1. **Lighting:** Replace indoor lighting with outdoor conditions, including much brighter sunlight, with a sun intensity well above the playroom's 3000, a sky dome, and hard shadows.
2. **Ground surfaces:** Replace the playroom floor with grass, soil, and paving.
3. **Distractors:** Add leaves, sticks, and stones that could be mistaken for balls.

For the first test set, I'd use small balls on grass under the dappled shade of a tree, then measure recall by ball-size bin.

Small balls can blend into the texture of grass, especially when shadows break up their outlines. That's a likely failure case for a detector trained in the playroom, so it's a useful place to start testing.

:::

## Module Challenge

Now try training on a new class. We make a dataset of new assets and train a detector that finds them.

Pick an object we own or care about. If we made a SimReady asset in the Authoring module, that's a good one to use. Then use the techniques from this module to build the dataset and train the detector. A coding agent and the Agent Tutor can guide the exploration. Training needs an NVIDIA GPU. The module's scripts place balls, toys and a person, so our agent will need to adapt them for the new object.

We don't give commands for this one. The module's pieces carry over:

- **Seeded generation:** render frames with the same seed and get the same dataset.
- **Randomization:** vary size, distance, light and floor.
- **Coverage and splits:** check which size and distance bins are empty, and split by layout.
- **Training:** fine-tune RT-DETR with the settings in `~/microduck/synthetic-data/training/`.
- **Scoring:** measure recall and trace the misses.

**What a good result shows:**

- **Labels:** The new class appears in our annotations, with a box count.
- **Coverage:** No size or distance bin is empty, or we can say why one is.
- **Held-out frames:** We know the recall on frames we didn't train on, split by box size.
- **Our own photos:** On photos we take of the real object, we know how many it finds, whether the boxes sit on the right thing and how many false alarms it raises.
- **The gap:** We can say in one sentence how our photos differ from our renders.
- **License:** We know the license of the asset we used.

## Get Feedback on Your Challenge

Post a few labeled frames, our scores and what our photos showed in the [NVIDIA Omniverse Discord](https://discord.com/invite/nvidiaomniverse). Other learners and the community can react to what you found.

We can also ask an agent to review the work first. Paste this prompt, and fill in the object and the paths:

```text
Coach me as I add a new class to a detector with synthetic data. My object is <object>. My dataset is in <path>, my trained detector is <path>, and my own photos of the real object are in <path>. If I need help thinking of objects to try, point me to SimReady Central (https://huggingface.co/spaces/nvidia/simready-central).

Don't write the answer for me. Ask questions and check my numbers.

1. Before I score it, ask what I expect the detector to get wrong (size, light or background) and which randomizer I'd change for that.
2. Check my annotations: the new class's box count, and whether any size or distance bin is empty.
3. Check my recall on held-out frames, split by box size.
4. On my own photos, count the objects found, the boxes on the wrong thing and the false alarms.
5. Ask which size or light bin explains the worst misses, and how my photos differ from my renders.

Say which numbers you checked yourself and which you took from me.
```

## Key Takeaways

There are four ideas worth carrying into your next project:

- **Start with your robot's camera.** Measure how a pretrained model performs from the viewpoint it will actually use before deciding what training data to generate.
- **Randomize with a purpose.** Choose ranges that reflect plausible conditions, and check the dataset statistics to make sure those ranges were applied.
- **Test beyond familiar conditions.** Two detectors can score equally well on held-out data but behave noticeably differently when the environment changes, as the random-light and fixed-light detectors demonstrated: on the shifted set, the random-light detector led by about 2 recall points for balls and 7 for people.
- **Measure the outcome, not just the detector.** Recall tells you how often the detector finds an object. Games won tells you whether those detections are good enough for the robot to complete its task.

## Go Further

If we'd like to extend what we've built, here are some directions to explore:

- **[Replicator tutorials](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/replicator_tutorials/index.html):** Perception-focused synthetic data generation, with worked examples.
- **[Synthetic data generation in Isaac Sim](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/synthetic_data_generation/index.html):** The broader overview of synthetic data tools and workflows.
- **[Replicator with Cosmos](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/replicator_tutorials/tutorial_replicator_cosmos.html):** Generating new synthetic data with Cosmos.
- **Train with TAO:** The Module Challenge trains with the `transformers` library. NVIDIA TAO fine-tunes the same model family and reads the COCO JSON that `to_coco.py` writes. See [RT-DETR in the TAO Toolkit documentation](https://docs.nvidia.com/tao/tao-toolkit/latest/text/cv_finetuning/pytorch/object_detection/rt_detr.html).
- **Explore person segmentation:** Try [PeopleSemSegNet in Isaac ROS](https://nvidia-isaac-ros.github.io/v/release-4.6/repositories_and_packages/isaac_ros_image_segmentation/isaac_ros_unet/index.html) to move beyond bounding boxes.
- **Explore more data-generation techniques:** Continue with the Cosmos, NuRec, and camera pages that follow.

```{include} ../_snippets/get-help-discord.md
```
