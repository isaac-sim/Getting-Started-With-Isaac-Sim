---
pager-prev: 00-before-you-start
pager-next: 02-your-first-dataset-of-the-ball
---

# Why the Duck Needs Perception

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

The real duck relies on its head camera to see the world. To play the ball game, it must recognize the ball and the person in each camera image.

On this page, we score a pretrained detector on the duck's camera frames. The figure shows held-out frames, which the detector never saw in training. On the left is the off-the-shelf detector, a public model trained on COCO, a dataset of everyday photos. On the right is the random-light detector, trained on rendered duck-camera images.

![Three held-out head-camera frames, one per row, each shown twice: the off-the-shelf detector on the left and the random-light detector on the right. Yellow boxes show ball detections and cyan boxes show person detections. A score above each frame reads "Balls found: 0 of 2" on the left and "Balls found: 2 of 2" on the right. The off-the-shelf detector draws no ball boxes at all. Red dashed boxes labeled "missed" mark the balls it failed to find, including a large ball close to the camera. Both detectors draw a cyan box on the person in the two frames that contain one. The random-light detector also draws a yellow box on both balls in every frame.](images/01-baseline-vs-detector-test.jpg)

## What the Ball Game Needs

To play the game, the duck needs to know two things:

- **Where the ball is**, so it can walk toward it and kick it.
- **Where the person is**, so it knows where to aim.

Both locations must be expressed as positions on the floor.

The first step is to find each object in the camera image.

There are several ways for a robot to understand an image, including object detection, segmentation, pose estimation and depth estimation.

For this game, we only need one position for each object. A bounding box gives us enough information to estimate that position, so we don't need a detailed outline of the object.

We'll use **object detection**, which identifies objects in an image and draws a bounding box around each one.

Replicator can generate three types of labels from the same `class` information:

- **Bounding boxes:** Rectangles showing where objects appear.
- **Semantic masks:** Pixel-level labels identifying each object's class.
- **Instance masks:** Pixel-level labels distinguishing individual objects.

We'll work with bounding boxes.

## Why a General Detector Struggles

The duck's camera sits about 25 cm above the floor. From that low angle, a nearby ball can take up much of the image.

That's very different from the sports-ball photos commonly found in COCO.

As a result, the off-the-shelf detector struggles even with large, nearby balls. It recognizes only about one-third of the balls with bounding boxes at least 64 pixels wide.

To understand how well a detector works, we'll measure two things:

- **Recall:** Of all the real balls in the images, how many did the detector find?
- **Precision:** Of all the boxes the detector labeled as balls, how many actually contain balls?

A detector might find most of the balls but also mistake other objects for balls. That's why we need both measurements.

On the held-out test set, the off-the-shelf detector has a ball precision of 0.80. In other words, roughly one in five of its ball detections is a false alarm.

Training with rendered images helps, but synthetic data has limitations too. Our simulated head camera represents the camera module on Pollen Robotics' duck, and the renderer's lighting may not match the lighting in a real room.

We'll keep those differences in mind when evaluating the detector.

## Measure the Off-the-Shelf Detector

Let's see how the pretrained detector performs on images from the duck's camera.

```{figure} images/01-test-set-grid.jpg
:alt: A 7 by 7 grid of 49 playroom frames from the duck's head camera, with no boxes drawn. The floors vary between wood, tile, marble, carpet and gray concrete. Balls of different sizes and colors sit among toys, crates, baskets, a teddy bear, a Rubik's cube, books, cups, paddles, apples, donuts and bananas. Some frames show a person's legs standing in the room.
:width: 100%

The held-out test frames from the duck's head camera that we score in this section.
```

**1. Run the detector on 50 frames from the provided held-out test set.**

Open a terminal and run:

```{code-block} bash
:class: copy-code run-code

cd ~/microduck/synthetic-data
venv/bin/python scripts/score_baseline.py
```

The script evaluates the detector and reports how many balls it finds, how many it misses and how many false alarms it produces.

A ball counts as found when a box with a score of at least 0.5 overlaps the true box with an IoU of at least 0.5. You can think of IoU as how much the two boxes overlap, on a scale from 0 (no overlap) to 1 (a perfect match). Partial overlap gives a value in between.

![Terminal recording showing score_baseline.py running on 50 frames using the CPU. The results show ball recall of 0.49, with 29 of 59 balls found and 6 false alarms. The script also lists missed balls, starting with the largest.](videos/01-score-baseline.mp4)

**2. Examine three missed balls.**

The script lists images where the detector missed a ball. Open three of those images in:

`datasets/held_out/images/`

Look closely at the balls the detector failed to recognize.

**Check:** Your terminal should show:

```{code-block} text
:class: terminal-output

ball   recall 0.49  (29 of 59 found)   false alarms 6
```

The detector finds 29 of the 59 balls.

**Check:** What do the missed balls have in common? Consider their size and distance from the camera.

:::{dropdown} Answer
The largest misses are big balls close to the camera. Those are the cases we'd expect a detector to find most easily.
:::

## Lower the Threshold

A detector assigns a confidence score to each prediction. The score threshold determines which predictions we keep.

So far, we've used a threshold of 0.5. Now we'll lower it to 0.3.

A lower threshold allows more predictions through, including ones the detector is less confident about.

**Predict:** Will lowering the threshold help the detector find more balls? What might happen to the number of false alarms?

Let's test both thresholds on 200 frames.

Run:

```{code-block} bash
:class: copy-code run-code

venv/bin/python scripts/score_baseline.py --frames 200 --sweep 0.3,0.5
```

The graph below sweeps thresholds from 0.1 to 0.9. You don't need to run the full sweep, but it can be instructive to do so.

![Graph showing ball recall and false alarms across different score thresholds on 200 frames. As the threshold decreases from 0.9 to 0.1, recall increases gradually while false alarms increase more quickly. At threshold 0.5, recall is 0.50 with 35 false alarms. At threshold 0.3, recall is 0.59 with 62 false alarms.](images/01-threshold-tradeoff.png)

Here's what happens when we lower the threshold on 200 frames, and on the first 50 frames of the same set:

| Frames | Threshold | Balls found | Ball recall | False alarms |
|---|---|---|---|---|
| 200 | 0.5 | 120 of 242 | 0.50 | 35 |
| 200 | 0.3 | 142 of 242 | 0.59 | 62 |
| 50 | 0.5 | 29 of 59 | 0.49 | 6 |
| 50 | 0.3 | 35 of 59 | 0.59 | 9 |

On both sets, the lower threshold finds more balls and also produces more false alarms.

This is the trade-off between recall and false alarms. A lower threshold helps us find more objects, but it also increases the chance of detecting something that isn't there.

## Practice

### Challenge

So far, we've focused on detecting balls. Now let's see how well the same detector recognizes people.

Score the off-the-shelf detector on 200 frames of the held-out test set and read the `person` line of the output.

**Predict:** Will the detector find people more often or less often than it found balls? Then run it and compare the two recalls.

Your person recall should be within 0.05 of the reference.

:::{dropdown} Reference solution

Run:

```{code-block} bash
:class: copy-code run-code

venv/bin/python scripts/score_baseline.py --frames 200
```

Expected recall on 200 frames:

| Class | Recall |
|---|---|
| Person | 0.81 |
| Ball | 0.50 |

The detector finds people much more often than balls. COCO contains many photos of people but few small sports balls, so the pretrained detector has seen far more of the first.

:::

### Check Your Understanding

**1. COCO already includes a `person` class. Why might we still need a detector trained on synthetic images of people?**

:::{dropdown} Answer

The duck sees people from only about 25 cm above the floor. From that angle, the camera often captures mostly legs and feet, with the upper body cut off by the top of the image.

Most COCO photos show people from a more typical camera height, so the pretrained detector may struggle with the duck's viewpoint.

We can see the difference in the results. On 200 held-out frames, the off-the-shelf detector's person recall is 0.81. The random-light detector, which we trained on rendered images from the duck's camera, reaches 0.99.

Training on images that match the robot's viewpoint helps the detector recognize what the robot actually sees.

:::

**2. A pretrained detector performs well on ordinary photos. What should you measure before relying on it for your robot?**

:::{dropdown} Answer

Evaluate the detector using images that match your robot's camera height, viewpoint and lighting.

Measure both recall and precision, and compare performance across different object sizes and conditions.

Don't rely on a single overall score. A detector might perform well on average but still struggle with specific cases, such as small, distant balls.

:::

## Key Takeaways

- **Test before training.** Measure how well a pretrained detector works on images from your robot's viewpoint before deciding whether to fine-tune it.
- **A familiar class doesn't guarantee good detection.** Even if COCO includes balls and people, a detector trained on COCO may struggle to recognize them from a low camera angle.
- **Thresholds involve trade-offs.** Lowering the confidence threshold can improve recall, but it can also increase false alarms. Always examine both.

## Go Further

Explore [PeopleSemSegNet in Isaac ROS](https://nvidia-isaac-ros.github.io/v/release-4.6/repositories_and_packages/isaac_ros_image_segmentation/isaac_ros_unet/index.html), a pretrained people-segmentation model.

Unlike the object detector used in this lesson, a segmentation model identifies the pixels belonging to a person rather than drawing a bounding box. It's another approach worth exploring when building a robot's perception system.
