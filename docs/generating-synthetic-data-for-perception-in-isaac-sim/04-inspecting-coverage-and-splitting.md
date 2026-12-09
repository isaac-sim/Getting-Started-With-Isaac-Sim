---
pager-prev: 03-closing-the-gap-with-randomization
pager-next: 05-how-the-detector-was-trained
---

# Inspecting Coverage and Splitting

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

The course's detectors trained on 5,000 rendered frames. A high frame count doesn't show that the dataset covers every situation. We must count the examples of each situation.

In this lesson, we measure gaps in your seeded frames, fill one particular gap, and then build a training and validation split.

**Predict:** How many ball boxes in those frames are smaller than 16 pixels across?

:::{dropdown} Answer
Only 405 of the 4,681 ball boxes (about 9%) are smaller than 16 pixels. Large balls are much better represented than small ones, despite the dataset's 5,000 frames. The table below shows every size bin.
:::

You'll use the seeded frames you generated in *Closing the Gap With Randomization*. Run the analysis commands from `~/microduck/synthetic-data`. Run rendering commands that begin with `./python.sh` from the Isaac Sim folder.

## Measure Coverage Where It Matters

To find gaps in a dataset, we group examples by factors that affect detection. Example factors include ball-box size, ball distance, lighting, and whether a person appears in the frame.

Here are the ball boxes in the course's training set and in the held-out test set, grouped by size:

| Ball-box size (px, longest side) | Training set (4,681 boxes) | Held-out test set (1,190 boxes) |
|---|---|---|
| Under 16 | 405 (9%) | 109 (9%) |
| 16–32 | 1,084 (23%) | 265 (22%) |
| 32–64 | 1,437 (31%) | 364 (31%) |
| 64 or more | 1,755 (37%) | 452 (38%) |

Every detector performs worst on the under-16 group. Small balls are also scarce in the training set, where they account for only about 9% of ball boxes.

## Measure and Fill a Coverage Gap

Let's check your seeded dataset and add examples to its least-represented group (or *bin*).

1. Convert your 500 seeded frames to COCO format with `to_coco.py`. COCO is a standard JSON layout for detection labels: a list of images, their boxes, and the categories. `coverage.py` and the training scripts read it, and `to_coco.py` also records each ball's distance for the coverage count. Here COCO means this label format. We'll look at an example in [COCO and Splits](#coco-and-splits).

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/microduck/synthetic-data
   venv/bin/python scripts/to_coco.py datasets/seeded_500
   ```

   `to_coco.py` reads each frame's image, box files and labels. It drops tiny or mostly hidden boxes and writes a `_coco` folder.

2. Use `coverage.py` to count examples in each bin:

   ```{code-block} bash
   :class: copy-code run-code

   venv/bin/python scripts/coverage.py datasets/seeded_500_coco
   ```

   `coverage.py` reads its `annotations.json` and counts ball boxes by size, distance and brightness, and frames that have a person. Your output will look similar to this:

   ```text
   500 images, 534 ball boxes, 271 person boxes -> datasets/seeded_500_coco

   == seeded_500_coco: 500 frames, 534 ball boxes
     ball size (px, longest side)     <16: 27 (5%)  16-32: 131 (25%)  32-64: 183 (34%)  >=64: 193 (36%)
     ball distance (m)                0.2-0.5: 155 (27%)  0.5-1: 220 (39%)  1-2: 138 (24%)  2-3: 52 (9%)  >=3: 0 (0%)
     …
   ```

3. Identify the least-represented bin that matters. Often, detectors perform worse on small objects. Read it from the size table. That bin holds balls smaller than 16 pixels: about 27 of 534 ball boxes (5%), compared with 9% in the course's training set.

4. Add 100 frames with balls placed 2–3 meters from the camera. Intuitively, when objects are placed further from the camera, it will be smaller in the frame.

5. Run the rendering command from the Isaac Sim folder:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/isaacsim
   ./python.sh ~/microduck/synthetic-data/scripts/generate.py \
       --seed 2 --n 100 --ball-distance 2 3 --out far_topup
   ```

6. Run the rest from `~/microduck/synthetic-data` to convert the new frames and compare coverage:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/microduck/synthetic-data
   venv/bin/python scripts/to_coco.py datasets/far_topup
   venv/bin/python scripts/coverage.py datasets/seeded_500_coco datasets/far_topup_coco \
       --labels "seeded 500" "+100 far" --png coverage.png
   ```

Your output will look like this:

```text
100 images, 70 ball boxes, 58 person boxes -> datasets/far_topup_coco

== seeded 500: 500 frames, 534 ball boxes
  …
== +100 far (cumulative): 600 frames, 604 ball boxes
  ball size (px, longest side)     <16: 63 (10%)  16-32: 161 (27%)  32-64: 187 (31%)  >=64: 193 (32%)
  ball distance (m)                0.2-0.5: 155 (23%)  0.5-1: 220 (32%)  1-2: 138 (20%)  2-3: 172 (25%)  >=3: 0 (0%)
  …

chart: coverage.png
```

We want at least 8% of ball boxes under 16 px and at least 20% in the 2–3 m bin. The script saves the four comparison charts below as `coverage.png`.

![Four bar charts from coverage.py comparing a 500-frame seeded run with the same run plus 100 far-ball frames: ball box size, ball distance, light level and person in frame; the under-16-px and 2–3 m bars grow after the top-up](images/04a-coverage.png)

We use a different seed for the extra frames. Reusing seed 1 would repeat the camera positions, toys, and lighting from the first 100 layouts, producing examples that are too similar to frames we already have.

## Check Two Variables Together

Looking at one variable at a time can hide important gaps. To see why, we'll deliberately remove frames that show a faraway ball in dim lighting.

`make_far_bright.py` copies your seeded dataset to `datasets/seeded_500_coco_far_bright` and leaves out about 3% of the frames. Each removed frame has a far ball (2 m or more) in a dim image (brightness under 110). In the copy, far balls appear only in bright light.

```{code-block} bash
:class: copy-code run-code

venv/bin/python scripts/make_far_bright.py datasets/seeded_500_coco
venv/bin/python scripts/coverage.py datasets/seeded_500_coco_far_bright
```

The individual counts still look reasonable: balls 2–3 m away account for 7%, and roughly one-third of frames have brightness below 110. Neither count reveals that the combination of *far away* and *dim lighting* is missing.

To find that gap, cross-tabulate distance and lighting:

```{code-block} bash
:class: copy-code run-code

venv/bin/python scripts/coverage.py datasets/seeded_500_coco_far_bright --cross
```

![Two distance-by-light tables of ball counts. On the full seeded set every cell has balls, with 1 and 15 in the far, dim corner. On the far_bright copy those two cells, 2–3 m with brightness under 60 and 60–110, are outlined in red and hold 0](images/04-cross-distance-light.png)

This missing combination matters because the detectors struggle most when balls are both far away and poorly lit.

## COCO and Splits

Before training a detector, we need to convert the frames to COCO format and divide them into training and validation sets. How we divide them matters.

Imagine a detector receives an unusually high evaluation score. On closer inspection, the evaluation frames use the same scene layouts as its training frames.

**Predict:** What happens when evaluation and training frames share layouts?

:::{dropdown} Answer
The score can be misleadingly high. The model has already seen nearly identical scenes during training, so the evaluation tells us less about how well it handles new layouts.
:::

**COCO format** represents a dataset using a JSON file that lists images, annotations, and categories. Our dataset has two classes: `ball` = 1 and `person` = 2. Here is one image and one ball box from an `annotations.json`, trimmed to the main fields:

```json
{"categories": [{"id": 1, "name": "ball"}, {"id": 2, "name": "person"}],
 "images": [{"id": 0, "file_name": "000000.jpg", "width": 640, "height": 360}],
 "annotations": [{"image_id": 0, "category_id": 1, "bbox": [412.0, 224.0, 40.0, 39.0]}]}
```

Each `bbox` is `[x, y, width, height]` in pixels.

A **layout** is a seed and a frame number. It fixes where `generate.py` puts the camera, balls, toys, and person. Runs with the same seed reuse layouts, even with different lighting. When frames of one layout land in both training and validation, that is **leakage**.

To prevent this overlap, we **split by layout**: every frame that shares a layout must belong to the same split, either training or validation.

The course also uses two kinds of evaluation sets:

- A **held-out** set uses new layouts, with conditions still within the training ranges.
- A **shifted** set uses conditions that go beyond one or more training ranges.

## Convert and Split the Dataset

The supplied detectors were trained on splits made this way. Here we'll build a small one and check that no layout lands on both sides.

A split can only leak when two datasets share layouts. You already have `seeded_500`. We'll render a second run from the same seed, so its 100 layouts repeat the first 100 of `seeded_500`. We'll use fixed lighting, as for the fixed-light detector, so the images differ while the layouts match.

1. Render the second run from the Isaac Sim folder:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/isaacsim
   ./python.sh ~/microduck/synthetic-data/scripts/generate.py \
       --seed 1 --n 100 --lighting fixed --out fixed_100
   ```

2. Convert it to COCO format from `~/microduck/synthetic-data`:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/microduck/synthetic-data
   venv/bin/python scripts/to_coco.py datasets/fixed_100
   ```

3. Split both datasets. `split.py` reads the two COCO folders and groups every image by layout. It sends each whole group to training or validation, then writes a folder for each. Frame 7 of both runs is the same layout, so both copies go to the same side.

   ```{code-block} bash
   :class: copy-code run-code

   venv/bin/python scripts/split.py datasets/seeded_500_coco datasets/fixed_100_coco --out datasets/split
   ```

The output looks like this:

```text
train    520 images     437 layouts     554 ball boxes     288 person boxes
val       80 images      63 layouts      85 ball boxes      39 person boxes
leakage check: 0 layouts in both train and val (OK)
```

`0 layouts in both` means no layout leaks between the two splits. Both splits also hold both classes.

The split is deterministic: a layout's seed and frame number always put it on the same side, so rerunning `split.py` never moves a frame between training and validation. The held-out test sets use separate seeds, so their layouts cannot overlap with either split.

## What Happens If We Split by Frame?

Now repeat the split, but group frames individually instead of keeping shared layouts together:

```{code-block} bash
:class: copy-code run-code

venv/bin/python scripts/split.py datasets/seeded_500_coco datasets/fixed_100_coco --by frame --out datasets/split_by_frame
```

**Predict:** Will the leakage check pass?

:::{dropdown} Answer
No. The leakage check ends with `(LEAK)` and reports some layouts in both train and val.

For example, frame 7 of the randomized-lighting run goes to training and frame 7 of the fixed-lighting run goes to validation. The two share a layout, so validation looks too easy. The score reads higher than the real skill.

This particular leakage requires multiple runs that share a seed. Within a single run, each frame has its own layout, so splitting that run by frame would not create this kind of overlap.

![Where each of the 500 layouts went. Split by layout: 437 layouts in train only, 63 in val only, 0 in both. Split by frame: 424 in train only, 55 in val only and 21, in red, in both](images/04-split-by-layout-vs-frame.png)
:::


## Practice

### Challenge

Find the least-represented `person` bin and add examples. `coverage.py` counts only whether a person is in the frame, so read person distances from `params.jsonl` with `stats.py`. The top-up passes when at least 20% of its person boxes are 3 m or farther.

:::{dropdown} Reference solution
In the seeded set of 500 frames, a person is placed in 286 frames and visible in 271. So the main coverage gap is not whether a person appears, but how far away that person is.

`ranges.json` allows person distances of 0.8–5 m, but only 13 of the 286 placed people (about 5%) are 3 m or farther. The room is small, so a distant person is hard to place.

To fill this gap, copy `ranges.json` and change only the person's settings to `"person": {"prob": 1.0, "distance_m": [3.0, 5.0]}`. Generate 100 frames with a new seed, passing the modified file through `--ranges`.

Aim for at least 20% of the resulting person boxes to show people 3 m or farther away. Run `stats.py` on the top-up's `params.jsonl` to read the distance values.
:::

### Check Your Understanding

1. **Your dataset has too few small, faraway balls. Should you render more faraway balls or change the camera to make them appear larger? What are the trade-offs?**

   :::{dropdown} Answer
   Render more faraway balls. This takes additional rendering time but keeps the training images consistent with the duck's real camera. The detector gets more practice recognizing the small balls it will actually see.

   A longer lens or higher resolution could make balls appear larger, but that would change the images relative to the duck's current camera setup. Higher resolution would also increase inference cost on the duck.
   :::

2. **Why can splitting by frame make a detector's evaluation score look too good?**

   :::{dropdown} Answer
   A frame-based split can put nearly identical images from the same layout in both training and validation. They may differ only in lighting or camera pose. The detector then receives credit for recognizing familiar scenes rather than proving it can handle new ones.
   :::

## Key Takeaways

- Measure coverage in the situations where the detector struggles, not just by total frame count.
- Check combinations of variables: individual counts can hide missing cases.
- Split by layout whenever multiple frames share the same layout, so training and validation remain separate.

## Go Further

Try **targeted generation**: adjust the randomizers to produce more examples in an underrepresented bin instead of rendering more examples of every kind.
