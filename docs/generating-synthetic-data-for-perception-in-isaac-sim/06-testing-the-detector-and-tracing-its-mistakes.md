---
pager-prev: 05-how-the-detector-was-trained
pager-next: 07-from-detections-to-the-ball-game
---

# Testing the Detector and Tracing Its Mistakes

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

The random-light and fixed-light detectors both find 92% of balls on the held-out set, which has frames like the ones they trained on. The real playroom won't look like those frames. The lamps dim in the evening and the floor changes. Then the duck starts to walk, and its camera blurs.

**Predict:** What happens to each when the lamps are dim and warm, the floor is one neither has seen, and the duck is walking?

:::{dropdown} Answer
Both lose recall, but the fixed-light detector loses more:

| Recall on the shifted set | Random-light | Fixed-light |
|---|---|---|
| Ball | 87% | 84% |
| Person | 77% | 70% |
:::

![Three dim frames from the shifted set, one per row, each shown three times: the off-the-shelf detector on the left, the random-light detector in the middle and the fixed-light detector on the right. Thin green boxes are the labels and yellow boxes are ball detections. The off-the-shelf column finds none of the balls in any row, the random-light detector finds all of them (2 of 2, 2 of 2 and 1 of 1), and the fixed-light detector finds 1 of 2, 1 of 2 and 0 of 1, with one false box in the bottom row](images/06a-shifted-grid.jpg)

We'll score both detectors on test sets built for those conditions, then trace the fixed-light detector's misses back to the frames its training set lacked. After that we'll score the detector the duck actually runs, `duck_ball_person.onnx`, in our own playroom. It is the random-light recipe plus look-alike toys.


You'll need the detectors and the three test sets in `~/microduck/synthetic-data/models/` and `datasets/` (see [One-Time Setup](00-before-you-start.md)).

## Recall, Precision and Shifted Sets

**Recall** is the share of real balls the detector boxed, and **precision** is the share of its boxes that were real balls. We'll read recall first, because a missed ball is what loses the game.

A box is a hit when it overlaps the true box enough. **IoU** is the shared area divided by the combined area. A hit needs an IoU of at least 0.5. The score threshold, also 0.5, decides which boxes we count at all.

The held-out set has conditions inside the training ranges. The other two sets go outside them. We use these names for the three sets from here on:

| Name | Directory | What changes |
|---|---|---|
| Held-out | `datasets/held_out` | Nothing, the conditions are inside the training ranges |
| Dim, warm | `datasets/dim_warm` | Dim warm light only |
| Shifted | `datasets/dim_new_floors_blur` | Dim warm light, unseen floors and motion blur |

## Score Both Detectors

The course files include 200 frames of each test set. Scoring three detectors on three sets takes about 3 minutes on a CPU and a few seconds on a GPU.

1. Score all three detectors on the three sets:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/microduck/synthetic-data
   venv/bin/python scripts/evaluate.py \
       --data datasets/held_out datasets/dim_warm datasets/dim_new_floors_blur \
       --model coco=models/rtdetr_v2_r18_coco.onnx \
               randomized=models/duck_ball_person_randomized_lighting.onnx \
               fixed=models/duck_ball_person_fixed_lighting.onnx
   ```

2. Read ball and person recall, precision and the size bins for each detector and set.

**Check:** Your run on the 200-frame sets should give about the 200-frame rows below. The 1,000-frame rows are the full test sets:

| Ball recall | Frames | Held-out | Dim, warm | Shifted |
|---|---|---|---|---|
| Off-the-shelf | 200 | 0.50 | 0.49 | 0.46 |
| Off-the-shelf | 1,000 | 0.48 | 0.48 | 0.42 |
| Fixed-light detector | 200 | 0.92 | 0.88 | 0.86 |
| Fixed-light detector | 1,000 | 0.92 | 0.88 | 0.84 |
| Random-light detector | 200 | 0.92 | 0.92 | 0.87 |
| Random-light detector | 1,000 | 0.92 | 0.92 | 0.87 |

![Ball precision–recall curves for the three detectors. On the held-out set, the random-light and fixed-light curves overlap near the top right and the off-the-shelf detector sits far to the left. On the shifted set, the random-light curve stays to the right of the fixed-light curve, and the dots at threshold 0.5 sit at recall 0.87 and 0.84](images/06-pr-curves.png)


Moving along a curve changes the score threshold, which trades recall against precision. The dot on each curve marks threshold 0.5.

## Where the Fixed-Light Detector Falls Behind

The two detectors differ in one variable, lighting randomization, so any gap between them should trace back to it. To find where the gap sits, we work down in this order:

- Start with the set. The two tie on held-out, and the gaps appear on the dim and shifted sets.
- Then the class. On the 1,000-frame shifted set, the random-light detector beats the fixed-light one by about 2 points for the ball.
- Then the size and blur bin. For balls of 16–32 px on shifted, the random-light detector again leads: 0.75 against 0.72 on the full 1,000 frames.

![Ball recall by box size, random-light beside fixed-light. On held-out the two are within 3 points in every bin. On shifted, the random-light detector leads at every size: under 16 px 0.51 against 0.45, 16–32 px 0.75 against 0.72 (outlined), 32–64 px 0.91 against 0.89, 64 px and up 0.96 against 0.95](images/06-recall-by-size.png)
- Finally, open the frames (see *Trace the Fixed-Light Detector's Misses* below).


Is the gap real? Two models scored on the same frames will differ a little by chance. A **bootstrap interval** tells us whether the gap between them is bigger than that. `compare.py` re-draws the test frames at random, with repeats, 2,000 times and recomputes the gap each time. The middle 95% of those gaps is the interval. If it doesn't include zero, the gap is unlikely to be chance from the frames we picked.

We read the interval for the random-light detector's ball recall minus the fixed-light detector's. On shifted it's clear of zero. On held-out it crosses zero.

| Ball recall, random-light − fixed-light | Frames | Gap | 95% interval |
|---|---|---|---|
| Shifted | 1,000 | +0.024 | +0.010 to +0.038 |
| Held-out | 1,000 | +0.007 | −0.001 to +0.015 |
| Shifted | 200 | +0.009 | −0.018 to +0.038 |
| Dim, warm | 200 | +0.031 | +0.009 to +0.057 |

You can check the 200-frame rows on your own sets, though the interval will be wider. On shifted it crosses zero, so those frames can't separate the two detectors there. The dim set can (use `--data datasets/dim_warm`).


   ```{code-block} bash
   :class: copy-code run-code

   venv/bin/python scripts/compare.py --data datasets/dim_new_floors_blur --a randomized --b fixed --cls ball
   ```

   `compare.py` reads the detections that `evaluate.py` saved in *Score Both Detectors*, so run that first.

The frames show a different kind of error too. On one shifted frame, the fixed-light detector draws a box that covers only part of a ball beside a crate. That counts as one miss and one false alarm.

## Coverage Gaps, Not Model Limits

The fixed-light detector misses far balls in dim light, and we want to know what to change.

**Predict:** Is the fix to deploy anyway, train longer, or change the data?

:::{dropdown} Answer
Change the data. The fixed-light detector's validation loss had already flattened, so more epochs won't show it light that isn't in the data. Its misses cluster in a condition its training frames lacked.
:::

When a model misses, we start by tracing the miss to the dataset that made it. The fixed-light detector's training frames had one fixed white light, so it had no dim warm light to learn from.

That makes the fixed-light detector's far-ball misses in dim light a coverage gap, so our fix is a randomizer change. Before settling on that, we rule out a wrong label. We open three of the misses in the grid below and confirm each label sits on a real ball. Other causes, such as a ball too small for the input resolution or a score slightly under the threshold, are in Check Your Understanding 3 below.


All the testing in this module happens in simulation, on rendered sets and in your own playroom. A real-camera test would add what the renderer doesn't produce, such as sensor noise and real-world lighting. Both belong to the sensing gap.

![A grid of the fixed-light detector's missed balls on the shifted set; each tile is labeled with the ball's box size in pixels and the frame's brightness, and most tiles are dark and small](images/06b-fixed-lighting-misses-shifted.jpg)

## Trace the Fixed-Light Detector's Misses


1. List the fixed-light detector's misses on the shifted set (`B` in the command) with their box size and brightness:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/microduck/synthetic-data
   venv/bin/python scripts/misses.py --data datasets/dim_new_floors_blur --model fixed=models/duck_ball_person_fixed_lighting.onnx
   ```

2. Read the table of misses by size bin and brightness.
3. Open the contact sheet that the script writes to `results/misses_B_dim_new_floors_blur.jpg`. The sheet shows up to 40 misses, with the label in red and any detection in yellow.
4. Run the same command for the random-light detector (`A`) and compare the two tables.

**Check:** On the 200-frame shifted set, you should see about these misses:

| Ball misses | Misses | Under 32 px | In blurred frames | Cut off at the edge |
|---|---|---|---|---|
| Fixed-light detector | 33 of 233 | 27 | 18 | 7 |
| Random-light detector | 31 of 233 | 25 | 20 | 5 |

For the fixed-light detector, that's about a third of the balls under 32 px (27 of 73) and fewer than one in twenty of the larger ones (6 of 160). The random-light detector misses about the same share of the small balls. Nearly every shifted frame is dim or dark, and many are blurred. State the gap in one sentence: small balls, mostly in dim or blurred frames. We split it by cause in *Light, Floor or Blur?*.


## Light, Floor or Blur?

The shifted set has dim warm light and floors no detector trained on, and half its frames are motion-blurred. Which of those costs the fixed-light detector the most?

To separate them, we use sets that change one thing at a time. The dim, warm set changes light only. Splitting the shifted set into sharp and blurred frames isolates blur. We'll use ball recall on the 1,000-frame sets:

| Detector | Held-out | Dim, warm (light) | Shifted, sharp (light + floors) | Shifted, blurred (light + floors + blur) |
|---|---|---|---|---|
| Fixed-light detector | 0.92 | 0.88 | 0.88 | 0.81 |
| Random-light detector | 0.92 | 0.92 | 0.91 | 0.83 |

We read the table in order: light alone, then the floors, then the blur. Light costs the fixed-light detector about 4 points and the random-light detector less than 1. The floors cost neither much. Blur costs the fixed-light detector about 7 points and the random-light detector about 8. The shifted set on its own could only tell us that the fixed-light detector fails there. Changing one thing at a time lets us say why.


## Ground Truth From Your Own Scene

The numbers above come from the course's test sets. The room you built has its own rug and toys, and its own light, so those numbers may not carry over.

**Predict:** Will the duck's detector hold up in the room you built?

Your playroom already carries `class` labels, so Replicator gives ground truth for any frame you render there. We score those frames the same way as the test sets, with recall and precision at the same threshold and overlap. We score the duck's detector alongside the randomized-lighting detector.

## Score the Detectors in Your Playroom

1. From the Isaac Sim folder, render 75 labeled frames from the head camera in your playroom. `render_first.py` needs Isaac Sim's own Python, which is why we run it with `./python.sh` instead of the scoring environment (use `--scene ~/microduck/synthetic-data/milestones/sdg-06-end.usda` to start from the reference room instead):

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/isaacsim
   ./python.sh ~/microduck/synthetic-data/scripts/render_first.py --no-golf --scene ~/microduck/synthetic-data/playroom_sdg.usda --n 75 --seed 6 --out own
   ```

2. Convert the frames:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/microduck/synthetic-data
   venv/bin/python scripts/to_coco.py datasets/own
   ```

3. Score the duck's detector and the random-light detector (`A`) on them:

   ```{code-block} bash
   :class: copy-code run-code

   venv/bin/python scripts/evaluate.py --data datasets/own_coco --model duck=models/duck_ball_person.onnx randomized=models/duck_ball_person_randomized_lighting.onnx
   ```

4. Open the misses with `misses.py --data datasets/own_coco --model randomized=models/duck_ball_person_randomized_lighting.onnx`, and a few hits from `datasets/own_coco/images/`.

**Check:** In the example room, the random-light detector finds 73 of 74 balls (recall 0.986, precision 0.97) and the duck's detector finds the same 73 (0.986, precision 0.68). Both find every person. The one ball both miss is half hidden between the person's feet.

![Six head-camera frames from the playroom: three hits in normal light and one in the dark with the random-light detector's boxes matching the labels, its one miss on a ball half hidden between the person's feet, and a false alarm from the duck's detector on the purple marble toy at 10% sunlight](images/06c-own-room-hits-misses.jpg)

Your own room's numbers will differ, especially the duck's detector's precision. A room with more toys gives it more look-alikes to box, and in the example room it already draws 34 false ball boxes. One ball is 1.4 points here, so treat a difference of one or two balls as noise.

The milestone `~/microduck/synthetic-data/milestones/sdg-06-end.usda` is the example room, with its lights listed at the top of the file.

## Lights Out

We'll turn off the room's main light, `/World/SunLight`, and leave everything else alone.

**Predict:** How far does recall drop compared with the random-light detector's dim-set number (0.92)?

Render the same 75 layouts three times, darker each time. `--light PRIM=INTENSITY` sets a light's intensity for the run. The sun's normal intensity is 3000, so 300 is 10%. The dome light's is 600, so 60 is 10%:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/isaacsim
   ./python.sh ~/microduck/synthetic-data/scripts/render_first.py --no-golf --scene ~/microduck/synthetic-data/playroom_sdg.usda --n 75 --seed 6 --out own_sun0 --light /World/SunLight=0
   ./python.sh ~/microduck/synthetic-data/scripts/render_first.py --no-golf --scene ~/microduck/synthetic-data/playroom_sdg.usda --n 75 --seed 6 --out own_sun10 --light /World/SunLight=300
   ./python.sh ~/microduck/synthetic-data/scripts/render_first.py --no-golf --scene ~/microduck/synthetic-data/playroom_sdg.usda --n 75 --seed 6 --out own_dark --light /World/SunLight=0 --light /World/DomeLight=60
   ```

Then convert and score each one from `~/microduck/synthetic-data` the same way as `own`, for example:

   ```{code-block} bash
   :class: copy-code run-code

   venv/bin/python scripts/to_coco.py datasets/own_sun0
   venv/bin/python scripts/evaluate.py --data datasets/own_sun0_coco --model duck=models/duck_ball_person.onnx randomized=models/duck_ball_person_randomized_lighting.onnx
   ```

:::{dropdown} Answer
Recall doesn't drop. Both detectors keep the recall they had in full light, 0.986, in all four renders. The darkest render, with the sun off and the dome light at 10%, is far darker than the other renders, as the table's brightness column shows. The room's light change is milder than the dim test set's warm, dim lamps. The balls here also stay within 2.6 m, where the detector is strongest.

| Render | Mean brightness (of 255) | Random-light detector, precision | Duck's detector, precision | Duck's detector, false ball boxes |
|---|---|---|---|---|
| Normal light | 179 | 0.97 | 0.68 | 34 |
| Sun off | 125 | 1.00 | 0.67 | 36 |
| Sun at 10% | 137 | 1.00 | 0.67 | 36 |
| Sun off, dome at 10% | 43 | 1.00 | 0.96 | 3 |

Something else shows up, though. The duck's detector draws false ball boxes, mostly on the small purple marble toy, so its precision is low until the room is nearly dark. In your room look-alike toys can cost precision long before they cost recall, so look at both numbers.
:::

## Practice

### Challenge

**Separate the two detectors on people.** Use `compare.py` to decide whether the random-light detector beats the fixed-light one on the dim set for the `person` class, and say how sure you are. You pass when you quote the interval and your verdict matches it.

:::{dropdown} Reference solution
```{code-block} bash
:class: copy-code run-code

venv/bin/python scripts/compare.py --data datasets/dim_warm --a randomized --b fixed --cls person
```
| Dim set, person recall | Random-light − fixed-light | 95% interval |
|---|---|---|
| 200 frames | +0.045 | +0.000 to +0.100 |
| 1,000 frames | +0.051 | +0.028 to +0.076 |

The 200-frame interval touches zero (the script prints that the gap could be chance), so those frames don't separate the two detectors on people in dim light. The full 1,000 frames do: the random-light detector is ahead by 3 to 8 points.

If an interval crosses zero, the verdict is "not separated by this set". "No difference" would claim more than the interval shows.
:::

**Write the data fix for the fixed-light detector.** Write it as a randomizer change with ranges. You pass when the ranges overlap the brighter half of the shifted set's light levels and you can say why.


:::{dropdown} Reference solution
Take the lighting from `ranges.json`'s random mode, which reaches down into the shifted set's range:

The reason is in the shifted set's own light, set beside the random mode's ranges:

| Light | Random mode, intensity | Random mode, color | Shifted set, intensity | Shifted set, color |
|---|---|---|---|---|
| Dome | 150–2000 | 2500–9000 K | 40–200 | 2200–3000 K |
| Sun | off or 500–6000 | 2500–7500 K | 0–300 | 2000 K |
| Lamp | off or 5,000–80,000 | 2200–6500 K | 5,000–40,000 | 2200–2900 K |

The random ranges overlap its brighter half and its lamp colors. The dim end (dome 40–150, 2200–2500 K) lies just beyond the training range, so it is a small extrapolation.

Then add motion blur on a share of frames (the shifted set uses 50%) and more floor materials. That is the random-light detector's recipe, and its recall on shifted is 0.87 against the fixed-light detector's 0.84.
:::

**Break your own room.** Find the single change to your room that drops the random-light detector's ball recall most. You pass when you can name the change and give the before and after recall.


:::{dropdown} Reference approach
Change one thing at a time from the same seed, so every run has the same layouts. You can change the lights (`--light PRIM=INTENSITY`), the floor material, the rug, or the toys near the balls.

In the example room, none of the light changes moved the random-light detector's recall (0.986 in all of them). Our earlier sections point at what might: smaller balls (farther away, or a smaller ball type) and blur. Floors no detector trained on are another candidate, though in the table above they cost it only about a point.

For the duck's detector, the purple marble costs precision in every render except the darkest: 34 false boxes in full light and 3 in the darkest. When you report a change, give recall and precision before and after, plus the number of balls, so one ball's worth of noise is visible.
:::

### Check Your Understanding

1. Two models tie on your test set. What test set would you build to separate them, and why?

   :::{dropdown} Answer
   Build one that shifts the variable the two models were trained differently on, and nothing else. For the random-light and fixed-light detectors that's lighting, so the dim, warm set. If you change several things at once, you learn that a model fails but not why.
   :::

2. A localization error counts against both recall and precision. Why?

   :::{dropdown} Answer
   A box that overlaps the ball by less than IoU 0.5 doesn't match it. The ball then counts as missed (recall), and the box counts as a false alarm (precision).
   :::

3. What else could cause a miss that you can't trace to any coverage gap?

   :::{dropdown} Answer
   A wrong or missing label is one cause: the ball has no box, so a correct detection counts as a false alarm. Other causes are a ball too small for the input resolution, a box that overlaps the label by less than IoU 0.5, or a score slightly under the threshold.
   :::

4. Your detector fails on real frames but not on any shifted set. What does that tell you about your shifted sets?

   :::{dropdown} Answer
   Your sets are missing a condition that the real frames have. The real frames differ along an axis none of the sets changes, often the sensor (noise, exposure) or content the scene lacked. Find that axis and build a set that shifts it.
   :::

5. Your room scores 10 points below the reference. Name two causes you'd check first.

   :::{dropdown} Answer
   Check the labels first. An unlabeled ball, or a toy labeled `ball`, shows up as a miss or a false alarm that isn't the detector's fault, and you can draw the boxes with `overlay.py` to see them.

   Then look at what the frames hold: more small or far balls, darker light, or a floor or rug unlike anything in training. `misses.py` tags each miss with its size and light level.
   :::

Note your playroom's ball recall and the change that hurt it most.

## Key Takeaways

- A tie on held-out data says nothing about the conditions you didn't test.
- Read the size bins before the headline number, and count a gap once its interval clears zero.
- Before you retrain, find the frames the training set lacked. Rule out labels, resolution and the threshold before you blame the model.
- Your own scene is a test set too: label it, and score the model in the scene it will work in.

## Go Further

- Fine-tune with your data fix using the [TAO RT-DETR docs](https://docs.nvidia.com/tao/tao-toolkit/latest/text/cv_finetuning/pytorch/object_detection/rt_detr.html).
- Swap the person for a walking character (see *Walking People*) and re-score the person class.
