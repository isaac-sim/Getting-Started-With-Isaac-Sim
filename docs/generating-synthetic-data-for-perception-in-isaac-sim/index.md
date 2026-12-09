# Generating Synthetic Data for Perception in Isaac Sim

![The Microduck plays the ball game on its own camera in the playroom, with the real detector. At the top right, the head-camera view shows the detector's boxes on the ball and the person. A panel at the right plots the floor positions the duck estimated from those boxes against the true positions, with the ball game's state machine below. The duck walks in, lines up with the blue ball and stands still once the game is done.](videos/sdg-hero.mp4)

By the end of the module, the Microduck will use its camera to find the ball and the person, allowing the ball game to run on visual detections instead of simulator-provided positions.

In this module, you build a perception system for the duck from scratch, starting with the data. We'll use Isaac Sim Replicator to create randomized, annotated datasets by renders the playroom thousands of times, changing the balls, toys, people, lighting and camera settings from one image to the next. We'll train an object detector on those images, and test it on scenes it hasn't seen. We'll also introduce solutions to common detection issues.



````{only} html

```{raw} html
<figure>
  <iframe class="interactive-learning-diagram" src="../_static/interactive/sdg-workflow.html" title="From synthetic data to a perception model: five steps from rendering randomized scenes to running the detector in the ball game. Select a step to open its lesson." loading="lazy" style="display:block; width:100%; height:480px; border:0;"></iframe>
</figure>
```

````

## What You'll Learn

This module guides you through the following topics:

1. **Why the Duck Needs Perception:** Evaluate an off-the-shelf object detector using the Microduck's camera and investigate why it fails to detect most balls.
2. **Your First Dataset of the Ball:** Generate labeled images from the head-mounted camera and inspect the bounding-box annotations.
3. **Closing the Gap With Randomization:** Identify differences between simulated and real-world images. Use domain randomization to vary balls, toys, people, lighting, and camera settings within realistic ranges.
4. **Inspecting Coverage and Splitting:** Identify gaps in dataset coverage and divide the data into training and test sets without allowing the same scene layouts to appear in both.
5. **How the Detector Was Trained:** Explore the training configuration and learning curves of the two comparison detectors.
6. **Testing the Detector and Tracing Its Mistakes:** Compare detector performance on held-out and shifted test sets, investigate detection failures, and evaluate the Microduck's detector in your virtual playroom.
7. **From Detections to the Ball Game:** Convert object detections into floor positions and run the ball game using camera-based perception.
8. **Choosing a Generation Technique:** Compare Replicator, Cosmos, and NuRec, and select the most appropriate technique for a given data-generation task.

After the conclusion, the Go Further sections cover Cosmos, NuRec, simulated cameras, walking people, and image captioning.

## Learning Objectives

By the end of this module, you'll be able to:

```{learning-objectives}
- Compare synthetic and real-world data collection in terms of cost, coverage, and limitations.
- Generate annotated synthetic datasets in Isaac Sim using Replicator and domain randomization.
- Evaluate synthetic datasets and trained models using held-out and shifted test data.
- Select an appropriate data-generation technique for a specific use case and explain your reasoning.
- Investigate model failures and connect them to gaps in the training dataset or the simulated environment.
```

:::{toctree}
:maxdepth: 2
:hidden:

Overview <self>
00-before-you-start
01-why-the-duck-needs-perception
02-your-first-dataset-of-the-ball
03-closing-the-gap-with-randomization
04-inspecting-coverage-and-splitting
05-how-the-detector-was-trained
06-testing-the-detector-and-tracing-its-mistakes
07-from-detections-to-the-ball-game
08-choosing-a-generation-technique
09-conclusion
O3-cosmos-new-appearance-from-the-same-labels
O2-nurec-in-a-data-run
O5-how-close-is-the-sim-camera
O6-walking-people
O7-captioning-frames-with-a-vlm
:::
