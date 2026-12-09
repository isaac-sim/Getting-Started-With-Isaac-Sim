---
pager-prev: 06-testing-the-detector-and-tracing-its-mistakes
pager-next: 08-choosing-a-generation-technique
---

# From Detections to the Ball Game

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

The detector can tell us where a ball appears in an image. But the ball game needs more than a bounding box. It needs to know where the ball is relative to the duck: for example, 1.4 m ahead and 0.2 m to the left. Isaac Sim can supply those positions directly through `/ball_estimate` and `/person_estimate`. Here, we'll replace that ground-truth shortcut with estimates from the camera, and then ask which of our detectors plays the game best.

**Predict:** If the ball is twice as far away, how does its box change? Can you get its distance from that when balls come in many sizes?

:::{dropdown} Answer

The box becomes about half as wide. But estimating distance from box width requires knowing the ball's actual diameter, which we don't have. A 43 mm golf ball at 1 m has a box the same size as a 120 mm ball at 2.8 m.

:::

![The duck walks to the ball, lines up and kicks it toward the standing person; the ball rolls and stops near the person's feet. An inset in the top right shows the head camera with the detector's orange ball box and cyan person box. Captions at the lower left name the ball game's state: approach, align and line_up, then kick.](videos/07b-game-on-perception.mp4)

## The Ground-Plane Ray

The detector tells us where the ball is in the camera image, but the game needs to know where the ball is on the floor. We can take a geometric approach to solving this problem.

Imagine casting a ray from the camera: a straight line that starts at the lens, passes through a pixel in the image, and extends into the room. This ray represents the camera's line of sight. The worked example below shows how it works.

For a ball resting on the floor, we cast the ray through the center of its bounding box and find where it reaches the height of the ball's center, one radius above the floor. For a standing person, we cast the ray through the feet and find where it meets the floor.

These intersection points give us the positions the game needs. To calculate them, we also need the camera's height and pitch, which we get from the robot's transforms (TF).

How else could a camera give us a 3D position? A depth camera or stereo would work, but the real duck has only an RGB camera. The ball can come in a range of sizes, so a box's width alone can't give distance. That makes the ground plane our practical option.

Let's calculate the range for one frame from the head camera, which renders 640×360 images with a 62° field of view:

The steps are:

- **Focal length in pixels, fx.** It is half the image width over the tangent of half the field of view.
- **Ray angle.** The detector's ball box is centered at row 223.5, which is 43.5 px below the image center, so the ray points below the optical axis by the angle whose tangent is 43.5 / fx.
- **Dip below horizontal.** The camera is pitched 4.12° down (from TF), and that adds to the ray angle.
- **Range.** The camera is 0.248 m up, and this frame's ball, about 10 cm across rather than the 120 mm game ball, has its center 0.0485 m up. The ray meets that height after the drop divided by the tangent of the dip.

```{code-block} text
fx     = 320 / tan 31°                  = 532.6 px
angle  = atan(43.5 / 532.6)             = 4.67°
dip    = 4.12° + 4.67°                  = 8.79°
range  = (0.248 − 0.0485) / tan 8.79°   = 1.290 m
```

The true range is 1.291 m, so the estimate is within 1 mm. We worked it with unrounded values.

![Left: a head-camera frame with the duck's detector's ball box; the box center at row 223.5 sits 43.5 px below the image center line at row 180. Right: a side view with the vertical scale stretched, the camera 0.248 m up, the optical axis 4.12° down and the ray 8.79° below horizontal meeting the ball's center height at 1.290 m](images/07-ground-plane-ray.jpg)

At 1280×720 the offset and fx both double, so the angle and the range come out the same.

![Two plots. Left: estimated against true range for the ball with the right camera height, the ball with the camera told 5 cm too high, and the person's feet; the correct-height ball points sit on the diagonal. Right: median signed error by range bin, flat near zero for the correct height and growing with distance for the 5 cm offset](images/07a-estimates-vs-truth.jpg)

## Check the Ray Against Truth

The course's perception node, in the `duck_perception` package, does this calculation for every frame. It reads images from the head camera and camera poses from TF, then publishes `/ball_estimate` and `/person_estimate`. You built it in the SIL module, and we'll run it in the game below. First we check its geometry on rendered walking-pose frames, where we know the true position of every ball.

First, render the 300-frame walking-camera set from the Isaac Sim folder. This takes about 2 to 5 minutes, depending on shader cache, and writes `~/microduck/synthetic-data/datasets/walking_camera/` with images, COCO labels and `meta.jsonl` camera poses:

  ```{code-block} bash
  :class: copy-code run-code

  cd ~/isaacsim
  ./python.sh ~/microduck/synthetic-data/scripts/render_walking_camera.py
  ```

`offline_check` runs the node's own detection and geometry code over those frames without ROS, then compares each estimate with the true position. Install the package into the scoring environment once, then run it on the host:

  ```{code-block} bash
  :class: copy-code run-code

  cd ~/microduck/synthetic-data
  venv/bin/pip install -e ~/microduck/ros2_ws/src/duck_perception
  venv/bin/offline_check --data datasets/walking_camera --model duck --scale 0.5
  ```

The check takes about a minute on a CPU and prints a JSON summary. `--scale 0.5` runs the detector on 640×360 copies of the 1280×720 frames, the head camera's size.

**Check:** `offline_check` prints one table per measurement, with a row for each range bin. `ball:det_clip_range_err` is the ball's range error (the estimate minus the true range) from the detector's boxes, which is what the node uses. The `gt_` tables use the ground-truth boxes instead, which separates geometry error from detector error. Each row gives the `median` error and `p90_abs`, the 90th percentile of the absolute error. In `ball:det_clip_range_err`, the median is under 2 cm in every bin out to 3 m, with `p90_abs` under 2 cm out to 2 m and under 4 cm out to 3 m. Under `person:det_feetoff_range_err`, the median for the person's feet is under 10 cm out to 2 m.

## A Camera Height That's Off

Now let's introduce a calibration error. We'll tell the estimator that the camera is 5 cm higher than its actual position, without changing anything else.

**Predict:** Will the estimator place distant balls too close or too far away?

To measure the error at near and far ranges, add `--camera-height-offset 0.05` to the same `offline_check` command. Then read the `ball:det_clip_range_err` bins again.

:::{dropdown} Answer

Too far, at every range, by about a quarter of the distance:

| Range bin | Error with the camera 5 cm too high |
|---|---|
| 0.3–0.5 m | +0.14 m |
| 2–3 m | +0.62 m |

The ray meets the ball's height at (h − r) / tan(dip), and the ball's center sits about 0.19 m below the camera. So 5 cm more height is about 26% more range. That percentage barely changes with distance, which is why the error in meters grows. The person's feet sit on the floor, so their estimate uses the full camera height, about 0.24 m, and comes out about 20% too far.

:::

On the real duck, the head nods while it walks, so the pitch won't hold still. Its pitch is −6° ± 1.8°. A 1° error puts a ball at 1–1.5 m about 12% too far, and one at 1.5–2 m about 17% too far. So the node reads the camera's pose from TF at each image's timestamp instead of assuming a fixed mount.

:::{admonition} Editor's note
:class: note
We run the ball game through the SIL module's ROS 2 launch. This lesson builds on that module, so we don't repeat the ROS setup here.
:::

The ball game can now use positions estimated from the duck’s camera instead of ground truth. Both sources publish to the same topics, `/ball_estimate` and `/person_estimate`, so switching between them only takes one launch argument: `perception:=gt` for ground truth or `perception:=detector` for camera-based detection. The `model:=` argument selects which detector to use.

In the SIL module, the duck used ground-truth positions to deliver the 120 mm ball in most of its ten seeded games. Here, we’ll focus on a different question: can our detectors estimate positions reliably enough for the duck to play the game?

1. **In the Sim terminal**, copy the detectors from the detector pack next to the ones the SIL module used. The perception node looks for its model in `~/microduck/sil/models`:

   ```{code-block} bash
   :class: copy-code run-code

   mkdir -p ~/microduck/sil/models
   cp ~/microduck/synthetic-data/models/duck_ball_person*.onnx ~/microduck/sil/models/
   ```

2. **In the Isaac ROS terminal**, in the course folder, launch the nodes with the random-light detector. The launch starts `perception_node` from the `duck_perception` package, which you built in the SIL module. It also starts `frame_done`, which makes the simulation wait for the detector to finish each frame, so a slow detector doesn't change the game's timing:

   ```{code-block} bash
   :class: copy-code run-code

   ros2 launch duck_demo duck_demo.launch.py perception:=detector model:=randomized_lighting check_out:=$PWD/runs/randomized_lighting_2.json
   ```

3. In the Sim terminal, from the Isaac Sim folder, start seed 2:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/isaacsim
   ./python.sh ~/microduck/sil/sim_demo.py --scene ~/microduck/sil/sil-02-start.usda \
     --seed 2 --out ~/microduck/sil/runs/randomized_lighting_2
   ```

**Check:** The launch prints a line that starts `detector duck_ball_person_randomized_lighting.onnx`, and the game ends with a `RESULT` line. The seed-2 game can end in a delivery or a timeout, and which one you see depends on the model and on small timing differences. Both are valid results here: a lost game is what we trace in a later section.

The result file also holds what we checked offline. In `live_check`, `delivery_check` compares every `/ball_estimate` with the true ball position at the image's timestamp. Print the ball's part:

```{code-block} bash
:class: copy-code run-code

python3 -c "import json; print(json.load(open('runs/randomized_lighting_2.json'))['live_check']['ball'])"
```

**Check:** The median error for balls closer than 1 m (`'0-1m'`) is small, the same size as `offline_check` gave on the rendered frames. Beyond 1 m the error can be much larger, which is why the game gets some wrong positions even when the geometry is right. The ray that we checked against truth holds up in the live game.

## Compare the Detectors Over Ten Seeds

**Predict:** The pack has three detectors. The duck's detector is trained with the room's look-alike toys as unlabeled negatives. The random-light and fixed-light detectors differ only in lighting. Which wins the most of ten games in normal light? Which loses the most?

We run the same ten seeds for the random-light and fixed-light detectors, and reuse the `det_` runs from *Swapping In Perception* for the duck's detector. That is the same detector and the same seeds, so we don't play them twice. In the Isaac ROS terminal, start the launch loop:

```{code-block} bash
:class: copy-code run-code

for m in randomized_lighting fixed_lighting; do
  for s in {0..9}; do
    ros2 launch duck_demo duck_demo.launch.py perception:=detector model:=$m check_out:=$PWD/runs/${m}_$s.json
    sleep 5
  done
done
```

In the Sim terminal, run the same seeds in the same order:

```{code-block} bash
:class: copy-code run-code

for m in randomized_lighting fixed_lighting; do
  for s in {0..9}; do
    ./python.sh ~/microduck/sil/sim_demo.py --scene ~/microduck/sil/sil-02-start.usda \
      --seed $s --out ~/microduck/sil/runs/${m}_$s
  done
done
```

Each game runs up to 140 s of simulated time, and the simulation waits for the detector on every frame. Allow about 2 hours for the two sets. When both loops finish, print one table per detector in the Isaac ROS terminal:

```{code-block} bash
:class: copy-code run-code

for r in det randomized_lighting fixed_lighting; do python3 sweep_table.py runs/${r}_?.json | tail -1; done
```

**Check:** You get three summary lines, one for the duck's detector (`det`), the random-light detector and the fixed-light detector, each counting deliveries and falls. The detectors differ from each other, and all of them deliver fewer games than ground truth did. The [example results](#example-results) below show example counts for all six conditions.

For this experiment, games delivered is the most meaningful score: helping the duck complete the game is the point of perception. Recall above 0.9 on a test set doesn't guarantee the same success rate in a game, because each game needs many good detections in a row, at the angles and distances the game produces. Small timing differences also add up over a game, so your counts will differ somewhat from ours. A seed that delivered here can fail in your sweep.

## Trace a Loss Back to the Data

A lost game tells us the detector failed. It doesn't tell us what to change. The result file does. Its `estimates` list holds, for every ball estimate, the range from the camera and the error against truth. And the game's `search_s` is how long it spent turning to look because it had no ball at all. `trace_losses.py` sorts each run's ball estimates into the three kinds of failure that cost us games:

- **Missed ball.** There's no estimate, so the duck turns in place looking for one. The `search_s` column grows.
- **Wrong ball.** There's an estimate more than 0.5 m off the true ball, at a range over 0.5 m. The detector boxed a different ball, or a look-alike.
- **Range error.** The estimate is more than 0.5 m off at a range under 0.5 m. The ball is under the duck's head and partly out of frame, so the box and the ray both go wrong.

In the Isaac ROS terminal, in the course folder, run it on the random-light detector's games. To trace another detector, change the name in the path:

```{code-block} bash
:class: copy-code run-code

python3 trace_losses.py runs/randomized_lighting_?.json
```

**Check:** You get one row per seed and a total line. Missed balls show up as seconds in the last column, wrong balls and range errors as counts in the middle two. Most losses have one of them far larger than the others.

Each kind points to a different gap in the data. The fix for each is a change to the data, not a longer training run:

| What the table shows | What the detector lacked | Where we fix it |
|---|---|---|
| Missed balls, mostly in dim or far frames | Frames in the conditions the game visits: dim warm light, distant small balls | The lighting and distance ranges |
| Wrong ball | Other real balls, and look-alikes, labeled as not the game ball | The wooden ball and rings as unlabeled negatives, from the same lesson |
| Range error under 0.5 m | Balls under the head, cut by the frame edge | The coverage check, then rendering the gap |

The detector's `ball` class matches every real ball. The duck's detector was trained to ignore the wooden ball and rings, but it can't tell the game ball from a golf ball in the far corner. The game needs **the** ball, so a second real ball in the room leads the duck to the wrong corner.

## Dim Lights, Fixed-Light Detector


**Predict:** Under dim lighting, will the fixed-light detector deliver fewer games than the random-light detector?

`sim_demo.py` has a `--dim` option. It turns the room's dome and sun to a low, warm light (dome 120 at 2600 K, sun 150 at 2000 K) and dims the window panel, so the playroom looks like evening. The camera's exposure stays the same. We run `fixed_lighting` and `randomized_lighting` on the same seeds. A shorter run can end with both at zero, so we use all ten. In the Isaac ROS terminal:

```{code-block} bash
:class: copy-code run-code

for m in fixed_lighting randomized_lighting; do
  for s in {0..9}; do
    ros2 launch duck_demo duck_demo.launch.py perception:=detector model:=$m check_out:=$PWD/runs/${m}_dim_$s.json
    sleep 5
  done
done
```

In the Sim terminal, add `--dim` to the same command:

```{code-block} bash
:class: copy-code run-code

for m in fixed_lighting randomized_lighting; do
  for s in {0..9}; do
    ./python.sh ~/microduck/sil/sim_demo.py --scene ~/microduck/sil/sil-02-start.usda --dim \
      --seed $s --out ~/microduck/sil/runs/${m}_dim_$s
  done
done
```

Then run `sweep_table.py` and `trace_losses.py` on each set, as before. For each loss, read `trace_losses.py` to see whether a missed or misplaced detection contributed.

:::{dropdown} Answer

Yes, it delivered fewer, but the gap is small enough that seed-to-seed noise could explain part of it, so read it as a lean, not a result. The fixed-light detector was trained with one fixed white light, and the table shows it with more wrong-ball estimates than the random-light detector in dim light. Dim warm light moves colors and contrast away from what the fixed-light detector saw in training, while the random-light detector's training covered them. So the fixed-light detector's loss is mostly a misplaced ball, not a missed one, and the duck walks to the wrong place. Compare the dim rows with the normal-light rows in the same table to see how much the light cost each detector.

:::

## Example Results

The table and chart below hold example results for the six conditions: ground truth, the three detectors in normal light, and the random-light and fixed-light detectors in dim light. Each condition ran seeds 0 to 9. A game counts as delivered when the ball is delivered as in the SIL module, and a game that reaches 140 s without delivery is a timeout. The last columns come from `trace_losses.py`: the seconds the duck spent searching because it had no ball estimate, and the ball estimates that were more than 0.5 m off the true ball, split into wrong-ball estimates (at a range over 0.5 m) and close-range estimates (under 0.5 m).

| Condition | Delivered | Fell | Timed out | Median time of deliveries (s) | Search time, all seeds (s) | Wrong-ball estimates | Close-range estimates |
|---|---|---|---|---|---|---|---|
| Ground truth | 9 of 10 | 0 | 1 | 26.7 | 12 | – | – |
| Duck's detector | 6 of 10 | 0 | 4 | 78.5 | 327 | 142 | 113 |
| Random-light | 5 of 10 | 0 | 5 | 89.8 | 375 | 808 | 166 |
| Fixed-light | 3 of 10 | 0 | 7 | 21.2 | 405 | 714 | 137 |
| Random-light, dim | 6 of 10 | 0 | 4 | 78.4 | 444 | 358 | 89 |
| Fixed-light, dim | 4 of 10 | 0 | 6 | 81.0 | 346 | 588 | 177 |

![Bars of games delivered and falls out of ten seeds for six conditions: ground truth, the duck's detector, random-light, fixed-light, and random-light and fixed-light in dim light. Ground truth has the tallest bar and the fixed-light detector in normal light the shortest; each condition's falls are the hatched bar beside it](images/07-games-won.png)

:::{dropdown} Answer

In normal light the duck's detector delivered the most games of the three detectors and the fixed-light detector the fewest, though the duck's and random-light detectors are close enough that one game could swap them. Ground truth still delivered the most overall, so the detectors cost the duck games that perfect positions would have delivered.

The detectors lose their games by timeout and spend far more time searching than ground truth does. The wrong-ball column separates them: the duck's detector, which was trained with the room's look-alike toys as unlabeled negatives, produced far fewer wrong-ball estimates than the random-light and fixed-light detectors. Close-range estimates don't separate the detectors as clearly, so the gap is mostly about which ball the detector picks, not the ball under the head. The deliveries that did happen mostly took longer than ground truth's.

This is also why games delivered tells us more than recall. A detector can find the ball in most frames and still send the duck to the wrong corner.

:::

## Practice

### Challenge

**A clipped person.** Estimate the person's position when part of the person is out of frame and the feet are hidden. Clipped people are rare in rendered sets, so make them: cut the bottom of each frame so the person's box loses 15% of its height.

Today the node treats the box bottom as the feet, so a clipped person comes out too far away.

Your goal is to reduce the median position error between 0.5 and 2 m below 0.25 m with 15% of the person cut off, and do no worse than before on whole people.

:::{dropdown} Reference solution

The reference is `duck_perception/solutions/person_clipped.py` in the `duck_perception` package. When the box touches the bottom edge, it stops trusting the box bottom and uses two rules instead. The width rule says a standing person is about 0.40 m wide, so range ≈ 0.40 × fx / box width, along the ray through the box's center column. The edge bound says the feet are out of frame. The person is then nearer than where the bottom row of pixels meets the floor, and the range is clamped to that.

To measure it on a CPU against the `walking_camera` set we rendered in *Check the Ray Against Truth* (about a minute), run:

  ```{code-block} bash
  :class: copy-code run-code

  cd ~/microduck/synthetic-data
  venv/bin/person_clipped --data datasets/walking_camera --model duck
  ```

Between 0.5 and 2 m, the median position error is:

| Case | Node today | Reference solution |
|---|---|---|
| 15% cut off | 0.50 m | 0.23 m |
| Whole people | 0.07 m | 0.07 m |

With 30% cut off, the reference solution gives 0.36 m, because the person's width varies too much for the rule to do better.

:::

### Check Your Understanding

1. The ball sits on a cushion 10 cm off the floor. What does the ground-plane estimate report, and why?

   :::{dropdown} Answer

   A position too far away. The method assumes the ball's center is one radius above the floor, about 5 cm, so it extends the ray down to that height. On a cushion the center is about 15 cm up, so the ray really meets it much sooner. With the camera at 24 cm, the method assumes a 0.19 m drop where the real drop is 0.09 m, so the estimate comes out about twice as far as the ball (0.19 / 0.09).

   :::

2. Your robot's camera tilts 3° more than the camera setup says. Which estimates suffer most, near or far?

   :::{dropdown} Answer

   Far ones. The ray meets the floor at a shallower angle the farther the ball is, so the same angle error moves the hit point much more. Measured on the duck, a 1° error is about 6% at 0.3–0.5 m and 28% at 2–3 m, so 3° would make far estimates useless.

   :::

3. Your detector's recall rose 5 points but games won didn't change. Why might that be?

   :::{dropdown} Answer

   The games weren't lost on the balls it now finds. The losses we traced were a ball under the head that the camera can't see, another ball in a far corner, and long searches with no estimate at all. None of them depends on recall on the test set. Recall also counts every ball in every frame equally, while the game needs the one game ball at the moments it matters.

   :::

4. Which failure costs the game more: a missed ball for 0.3 s or a ball placed 20 cm off? Why?

   :::{dropdown} Answer

   The 20 cm error. The game remembers the last position and only calls a ball lost after 0.5 s without a detection, so a 0.3 s gap costs nothing. A ball placed 20 cm off sends the walk and the kick to the wrong spot, and the kick needs the ball within a few centimeters.

   :::

## Key Takeaways

- Ground-plane range estimates depend on knowing the camera's pose.

- Even small pitch errors can produce large range errors, especially far away.

- Evaluate perception by games delivered, not detector recall alone.

- Before changing the model, trace losses back to the detections or estimates that caused them.
