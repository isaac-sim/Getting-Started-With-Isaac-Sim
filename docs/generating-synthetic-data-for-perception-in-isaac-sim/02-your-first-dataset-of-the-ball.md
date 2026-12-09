---
pager-prev: 01-why-the-duck-needs-perception
pager-next: 03-closing-the-gap-with-randomization
---

# Your First Dataset of the Ball

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

To train the detector, we need images from the duck's head camera and bounding boxes that identify the balls and person in each image. The boxes are the training targets: the detector learns by comparing its guesses to them. Labeling thousands of frames by hand is slow, but a simulator knows where every object is, so Replicator can write exact boxes for free.

We'll start by adding a [SimReady](https://www.nvidia.com/en-us/glossary/simready/) golf ball to the playroom and rendering 20 frames. SimReady assets ship with semantic metadata that says what each object is. The main ball and person receive bounding boxes, but the golf ball doesn't, even though it's visible in the images.

**Predict:** Why does one ball get a box while the other doesn't?

:::{dropdown} Answer
The golf ball has no `class` label. The bounding-box annotator reports only prims with semantic labels. An unlabeled ball can appear in an image without appearing in its annotations.
:::

Once we label the golf ball, every visible ball gets a box:

![A 640×360 head-camera frame of the playroom with three boxes, each tagged with its class and size: the main ball near the left (ball 65x61), the person's legs in the middle (person 139x297), and a far ball to the right of the person (ball 11x11)](images/02a-labeled-frame.jpg)

We use `~/microduck/synthetic-data/playroom_sdg.usda` and the course files. If we're starting here, we save a copy of `~/microduck/synthetic-data/milestones/sdg-00-start.usda` as `playroom_sdg.usda`, as [One-Time Setup](00-before-you-start.md#open-your-starting-scene) shows.

## How Replicator Writes Labels

Replicator uses three parts to create a labeled dataset:

- A **render product** connects a camera prim to an image resolution. Here, we use the duck's head camera at 640×360. It keeps the same 62° field of view as the 1280×720 camera, but uses one-quarter as many pixels.
- **Annotators** read the rendered scene and generate labels. The 2D bounding-box annotator creates boxes for visible prims with semantic labels, such as `class: ball` or `class: person`. Different types of balls can share the `ball` class.
- A **writer** saves the images and annotations to disk.

An object without a semantic label can still appear in the rendered image, but the annotator won't give it a box.

## Render Your First Frames

We'll use the supplied `render_first.py` script. For each frame, it moves the balls and person to new, seeded positions on the floor. It then renders the duck's head camera. The script adds the SimReady golf ball at `/World/GolfBall` by default, so we don't need a flag for it. The `--scene` option picks the scene file and defaults to `~/microduck/synthetic-data/playroom_sdg.usda`. A seed fixes the random-number generator's starting value, so the same seed gives the same layout.

1. From the Isaac Sim folder, render 20 frames:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/isaacsim
   ./python.sh ~/microduck/synthetic-data/scripts/render_first.py
   ```

2. **Check:** Open a few `bounding_box_2d_tight_prim_paths_*.json` files in `~/microduck/synthetic-data/datasets/first20/`. They list the prims that received boxes. You'll see `/World/Ball120`, `/World/Person/Character`, and some toys. But `/World/GolfBall` is missing, even though it's visible in the images. The toys get boxes because they carry `class: toy`. The conversion to COCO format drops them, so the detector never trains on toy boxes.

3. Open a few `rgb_*.png` frames from `first20` and look for the golf ball. It should be in view in most of them, with no box.

4. Add the golf ball's label. The `--label-golf` flag runs these two lines of `render_first.py`, which give the ball `class: ball`:

   ```{code-block} python
   golf.ApplyAPI("SemanticsLabelsAPI", "class")
   golf.CreateAttribute("semantics:labels:class", Sdf.ValueTypeNames.TokenArray).Set(["ball"])
   ```

   In the Isaac Sim GUI, you can inspect the label under **Semantics** in the Property panel. The milestone `sdg-02-end.usda` contains a labeled golf ball at `/World/Balls/Golf`.

   ![The labeled golf ball in Isaac Sim: (1) Golf selected under World > Balls in the Stage panel, (2) its Semantics section in the Property panel showing class: ball next to the asset's own wikidata labels](images/02-golf-ball-label.png)

5. Render again with the label, which writes to `first20_labeled`, then check the new boxes:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/isaacsim
   ./python.sh ~/microduck/synthetic-data/scripts/render_first.py --label-golf
   ```

   **Check:** Open a few `bounding_box_2d_tight_prim_paths_*.json` files in `~/microduck/synthetic-data/datasets/first20_labeled/`. `/World/GolfBall` now appears in most of them, and `bounding_box_2d_tight_labels_*.json` maps it to `class: ball`.

## Render 50 Labeled Frames

Next we render 50 labeled frames into `labeled50`:

```{code-block} bash
:class: copy-code run-code

cd ~/isaacsim
./python.sh ~/microduck/synthetic-data/scripts/render_first.py --label-golf --n 50 --out labeled50
```

![The same layout before and after labeling. Left, from first20 with the golf ball unlabeled: the person has a box and the golf ball in the foreground, circled in red, has none. Right, from labeled50 with the label added: the golf ball gets an orange ball box](images/02-golf-unlabeled-vs-labeled.jpg)

**Check:** Visible balls of both types, along with the person, should now have boxes. A ball completely hidden behind the person's legs should not.

:::{dropdown} Prove it!
A seed fixes the random-number generator's starting value, so the same seed should give the same layout. We can check that claim. Render the same 50 frames again into a second folder:

```{code-block} bash
:class: copy-code run-code

cd ~/isaacsim
./python.sh ~/microduck/synthetic-data/scripts/render_first.py --label-golf --n 50 --out labeled50_b
```

Then compare the two datasets. Paste this prompt into your coding agent:

```text
Compare the datasets in ~/microduck/synthetic-data/datasets/labeled50 and
~/microduck/synthetic-data/datasets/labeled50_b. Both were rendered with
render_first.py --label-golf --n 50 and the same default seed. Check that both
folders have the same file names. Compare every bounding_box_2d_tight_*.json
file and report any frame where the boxes or labels differ. Compare the rgb_*.png
files too, and say whether they match exactly or only nearly. Tell me whether
the two runs match, and show the evidence.
```

You can also run the supplied script and look for `0 of 50 frames differ`:

```{code-block} bash
:class: copy-code run-code

cd ~/microduck/synthetic-data
venv/bin/python scripts/diff_labels.py datasets/labeled50 datasets/labeled50_b
```
:::

For a working reference scene, open `~/microduck/synthetic-data/milestones/sdg-02-end.usda`. It already includes the labeled golf ball.

## Box Size and Distance

The labels are now correct, but some boxes are very small. A golf ball far from the camera can get a box only about 9 pixels wide.

**Predict:** Can a detector reliably find a ball that small?

:::{dropdown} Answer
Balls smaller than 16 px are the hardest size bin to detect. On the held-out test set, the random-light detector found 79% of balls in that size range, compared with 99% of balls at least 64 px wide.
:::

A ball's apparent width decreases as its distance from the camera increases. At 640×360, the camera's focal length is about 532 px: half the 640 px width (320 px) divided by tan 31°, half the 62° field of view. For a 120 mm ball, this gives a simple estimate:

**Box width ≈ 64 px ÷ distance in meters**

For the 120 mm ball, the playroom measurements stay within 3 px of the estimate:

| Distance (m) | Estimated width (px) | Measured width (px) |
|---|---|---|
| 1 | 64 | 62 |
| 1.5 | 43 | 40 |
| 2 | 32 | 30 |

A smaller, 43 mm golf ball is only about 23 px wide at 1 m.

There's also a near-distance limit: in this scene's fixed head pose, the camera is about 25 cm above the floor and points straight ahead, so a ball closer than roughly 0.6 m falls below the image.

Detection gets less reliable below about 16 px, the smallest size bin `evaluate.py` reports and the one with the lowest recall for every detector we tested. Checking box sizes warns us before we evaluate.

![Four head-camera frames from labeled50 in a 2×2 sheet, as overlay.py draws them: orange ball boxes and blue person boxes, each tagged with its class and its size in pixels, from a 65x61 ball near the camera down to a 10x9 golf ball far away](images/02b-overlay.jpg)

## Read Box Sizes

1. Run `overlay.py` on the 50 labeled frames:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/microduck/synthetic-data
   venv/bin/python scripts/overlay.py datasets/labeled50
   ```

2. Examine the printed box widths, camera distances, and expected widths. Then open `datasets/labeled50/overlay/contact_sheet.png` to inspect the boxes visually.

**Check:** The average ratio of measured to expected width should be about 1.03 for the 120 mm ball and 1.09 for the golf ball. Balls below or to the side of the image center can appear slightly wider.

**Check:** Find the farthest ball with a box at least 16 px wide, and compare its width with the formula. A 120 mm ball at 2.5 m should be roughly 26 px.

## Faults to Try

### Stale Labels

Until now, the script has hidden unused balls by moving them out of view. Let's switch their visibility off instead.

**Predict:** Same seed, run twice with `--hide visibility`. Will the labels match?

![We compare two same-seed runs made with --hide visibility. The diff_labels.py output ends with many frames differing. One differing frame from each run sits side by side with the boxes drawn: one run has a box on empty floor and no box on a ball that is in view. The same comparison with --hide park ends with 0 of 50 frames differ.](videos/02-fault-stale-labels.mp4)

:::{dropdown} Try it yourself
Render two runs with `--hide visibility`, then compare their labels:

```{code-block} bash
:class: copy-code run-code

cd ~/isaacsim
./python.sh ~/microduck/synthetic-data/scripts/render_first.py --label-golf --n 50 --hide visibility --out vis50
./python.sh ~/microduck/synthetic-data/scripts/render_first.py --label-golf --n 50 --hide visibility --out vis50_b
cd ~/microduck/synthetic-data
venv/bin/python scripts/diff_labels.py datasets/vis50 datasets/vis50_b
```

Then repeat with the default `--hide park` and compare again:

```bash
cd ~/isaacsim
./python.sh ~/microduck/synthetic-data/scripts/render_first.py --label-golf --n 50 --hide park --out park50
./python.sh ~/microduck/synthetic-data/scripts/render_first.py --label-golf --n 50 --hide park --out park50_b
cd ~/microduck/synthetic-data
venv/bin/python scripts/diff_labels.py datasets/park50 datasets/park50_b
```
:::

:::{dropdown} Answer
No. Even with the same seed, the labels differ in many of the frames.

The problem is timing. The bounding-box annotator can lag a visibility change by one step, so some frames keep boxes from the previous layout.

In a differing frame, one of the two folders boxes empty floor and skips a ball that is in view. The fix is to **park unused objects beneath the floor and let the scene settle for one step**. This is the default `--hide park` behavior, and with it the comparison returns to `0 of 50 frames differ`.
:::

Auto labels are only as good as the scene state at the moment of capture. We diff two seeded runs before we train on a dataset.

With the same seed, the scene layout and labels reproduce, although the rendered pixels can differ slightly between runs. So any label difference is a bug we can catch, while a stale box in a hand-labeled real dataset would go unnoticed.

## Practice

### Challenge

**Add a third ball type.** Add a ping-pong ball and assign it the same `ball` class. Your solution passes when all three ball types receive boxes across 20 frames and two identical renders produce no label differences.

:::{dropdown} Reference solution
The playroom already includes an inactive SimReady ping-pong ball at `/World/Balls/PingPong`. Activate it and assign `class: ball`, just as you did for the golf ball. In `milestones/sdg-02-end.usda`, both balls are already active and labeled.

Render twice using `--scene ~/microduck/synthetic-data/milestones/sdg-02-end.usda --label-golf --n 20`, with a different output folder for each run. Then compare the labels. The expected result is `0 of 20 frames differ`.

The script also adds a golf ball at `/World/GolfBall`. That doesn't affect this exercise and lets you reuse the earlier command.
:::

**Find the golf ball's distance limit.** At 640×360, calculate the distance at which a golf ball becomes smaller than 16 px. Your answer should be within 10% of the reference value.

:::{dropdown} Reference solution
The expected width is approximately `532 px × 0.043 m ÷ distance`. Setting the width to 16 px gives:

`distance ≈ 532 × 0.043 ÷ 16 ≈ 1.4 m`

Check the result in the `overlay.py` output. Golf balls closer than about 1.4 m should generally be at least 16 px wide, while more distant ones should be smaller. The measured-to-expected width ratio is about 1.09.
:::

### Check Your Understanding

1. **The labels look correct in the frames you inspected. How could you detect an error in the frames you didn't open?**

   :::{dropdown} Answer
   Render the same seeded layout twice and compare the label files. Any differences indicate that the annotations depend on something other than the scene, such as when the annotator read it. Visual inspection alone can miss errors in frames you haven't checked.
   :::

2. **Why use one `ball` class for every ball type instead of a separate class for each?**

   :::{dropdown} Answer
   The ball game needs to know where a ball is, not what kind of ball it is. A shared class gives the detector more examples of that class and simplifies the game's input. Separate classes would also penalize the detector for confusing ball types that the game treats identically.
   :::

3. **The real camera captures 1280×720 images, but the detector resizes them to 640×640. Where do the ball's pixels get lost?**

   :::{dropdown} Answer
   During resizing. The image width drops from 1280 to 640 pixels, while its height changes from 720 to 640. A ball's box therefore loses half its width before reaching the detector. Rendering at 640×360 keeps the same image width as the detector's input, so the labeled box widths are close to those the detector sees.
   :::

## Key Takeaways

- **Label every relevant asset.** An unlabeled prim can appear in an image without receiving a bounding box.
- **Test repeatability.** Render the same seeded scene twice and compare labels before trusting a dataset generator.
- **Avoid stale annotations.** Park unused objects out of view and let the scene settle after changes.
- **Check object size in pixels.** Detection difficulty depends on both an object's physical size and its distance from the camera.

## Go Further

- Explore [Replicator's other annotators](https://docs.omniverse.nvidia.com/extensions/latest/ext_replicator/annotators_details.html), including semantic segmentation, instance segmentation, and depth, and consider when each would be useful.
- Read the *How Close Is the Sim Camera?* page to compare the simulated camera with a real camera module.
