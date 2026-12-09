---
pager-prev: 07-the-ball-game-as-a-sil-test
pager-next: 10-conclusion
---

# Swapping In Perception

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

On the real duck, the head camera is the only source of information about the ball and the person. The game has been taking their positions directly from the simulator. Here, we replace those ground-truth positions with estimates from the RT-DETR duck detector, which finds the ball and the person in the camera image.

**Predict:** The game delivers the ball on ground truth. How many deliveries do you expect when it uses the detector instead, and how long will each take?

:::{dropdown} Answer
The detector delivers fewer games than ground truth, and its deliveries take much longer, because the duck loses the ball and searches for it. The table and chart below show an example. Which seeds fail can change from run to run.
:::

## From a Box to a Floor Position

The detector draws bounding boxes around the ball and the person. A bounding box is the rectangle the detector draws around an object in the image. But kicking the ball requires their positions on the floor, and a box is a region of the image.

We convert each box into a floor position using a **ground-plane ray cast**. First, we take the bottom-center pixel of the box. Then we trace a ray from the camera through that pixel to the floor. The point where the ray intersects the floor (`z = 0` in `base_footprint`) becomes the estimated position. TF, ROS 2's transform library for coordinate frames, provides the camera's height and pitch at the image's timestamp.

```{figure} images/08-ray-cast.svg
:alt: A side view. The duck's head camera sits above the floor, and its height and pitch come from TF at the image's timestamp. In the head-camera image, the detector draws a box around the ball, and we take the box's bottom-center pixel. A ray from the camera through that pixel meets the floor plane, z = 0 in base_footprint, and that hit point is published as /ball_estimate. The ball's size is not used.
:width: 100%

Converting a bounding box's bottom-center pixel into a floor position.
```

We don't estimate distance from the ball's apparent size: balls can have different sizes, and the real duck doesn't have a depth camera.

The `perception` node publishes these positions on `/ball_estimate` and `/person_estimate`, the same topics the game already uses. It publishes an estimate only when it detects the object.

## Run the Game on the Detector

We'll use the course's perception node and detector. Setting `perception:=detector` starts `perception_node` from the `duck_perception` package. The node loads its detector file from `~/microduck/sil/models`, or from `~/microduck/synthetic-data/models` if that's where it finds one.

1. **In the Sim terminal**, copy the detector file into the course folder:

   ```{code-block} bash
   :class: copy-code run-code

   mkdir -p ~/microduck/sil/models
   cp ~/microduck/synthetic-data/models/duck_ball_person.onnx ~/microduck/sil/models/
   ```

2. **In the Isaac ROS terminal**, install the message package required by the detector:

   ```{code-block} bash
   :class: copy-code run-code

   sudo apt-get install -y ros-jazzy-vision-msgs
   ```

3. **Run seed 2** as before, but enable detector-based perception:

   ```{code-block} bash
   :class: copy-code run-code

   ros2 launch duck_demo duck_demo.launch.py perception:=detector check_out:=$PWD/runs/det_2.json
   ```

   The launch also starts `frame_done.py`. This makes the simulation wait until the detector finishes processing each frame, so a slower detector doesn't change the simulated game timing.

4. In the Sim terminal, start seed 2:

   ```bash
   cd ~/isaacsim
   ./python.sh ~/microduck/sil/sim_demo.py --scene ~/microduck/sil/sil-02-start.usda \
     --seed 2 --out ~/microduck/sil/runs/det_2
   ```

**Check:** Look for a launch-output line beginning with `detector duck_ball_person.onnx`. At the end of the run, you should also see a `RESULT` line.

The following images show the detector's bounding boxes on head-camera frames.

![Four head-camera frames in a grid with the detector's boxes: orange ball boxes from 65 pixels across down to 10, including far balls near the wall, and blue person boxes around the standing person's legs](../images/00-head-camera-boxes.jpg)

The `delivery_check.py` script also evaluates perception accuracy. In the result file's `live_check` field, it compares `/ball_estimate` and `/person_estimate` with ground truth at each image's timestamp. It then reports the median position error for different distance ranges.

**Check:** For a seed that delivers successfully, the median ball-position error at distances under 1 m should be only a few centimeters.

## The Same Ten Seeds

Now repeat the ten-seed sweep with `perception:=detector`. We name the result files `det_$s` instead of the ground-truth names. In the Isaac ROS terminal, in the course folder, start the launch loop:

```{code-block} bash
:class: copy-code run-code

for s in 0 1 2 3 4 5 6 7 8 9; do
  ros2 launch duck_demo duck_demo.launch.py perception:=detector check_out:=$PWD/runs/det_$s.json
  sleep 5
done
```

In the Sim terminal, from the Isaac Sim folder, run the same seeds one after the other:

```{code-block} bash
:class: copy-code run-code

for s in 0 1 2 3 4 5 6 7 8 9; do
  ./python.sh ~/microduck/sil/sim_demo.py --scene ~/microduck/sil/sil-02-start.usda \
    --seed $s --out ~/microduck/sil/runs/det_$s
done
```

When both loops finish, print the results table in the Isaac ROS terminal:

```{code-block} bash
:class: copy-code run-code

python3 sweep_table.py runs/det_?.json
```

Expect these runs to take much longer in real-world time: the simulation waits for the detector to finish every frame.

![Bar chart of the same 10 seeds with the detector, from an example run. Green bars end below the dashed 0.5 m pass line, with the number of kicks inside. Gray bars are timeouts that end at or above the line. The chart's title gives the delivered and fall counts](images/08-games-detector.png)

The example table is below. Your count will likely differ.

```{code-block} text
:class: terminal-output

seed     reason   sim_s  fell_at     state  kicks  ball_to_person_m
   0  delivered   34.98     None      done      2             0.287
   1  delivered  121.26     None  approach      1             0.324
   2  delivered    17.9     None      done      1             0.242
   3  delivered   19.26     None      done      1              0.24
   4    timeout   140.0     None  approach      2             0.499
   5  delivered   117.6     None     align      2             0.425
   6  delivered    66.2     None     align      2             0.407
   7    timeout   140.0     None  approach      0             1.384
   8  delivered  104.44     None  approach      3             0.239
   9    timeout   140.0     None     align      1             1.049
delivered 7/10, falls 0, median sim_s of deliveries 66.2
```

Compare the detector results with the ground-truth results for each seed. Focus first on seeds that succeeded with ground truth but failed with the detector. Those differences help us identify failures introduced by the perception pipeline.

## Tracing a Failure

Start by checking what the game believed was happening. `sweep_table.py` shows the final state of each run. The run's JSON file contains a timeline, sampled every 0.5 seconds, with the game's state, commands, and estimated ball position.

Next, inspect the `estimates` list. Each entry records when the estimate was made, how far the object was from the camera, and how much the estimate differed from ground truth. Comparing the timeline with these errors helps explain the game's decisions.

If a seed times out with the ball far from the person and no kick, run `trace_losses.py` on the result files to count, for each run, the ball estimates that were more than 0.5 m off the true ball at a range over 0.5 m, the estimates made from close range, and the seconds spent searching. The timed-out runs spend a long stretch searching, so for much of the game the duck was steering toward something that was not the game ball, or turning to find one.

Even some of the games that delivered were slow. Seeds 1, 5 and 8 took the longest, because the duck kept losing the ball and walking back to it. The detector labels every ball as `ball`, so it cannot distinguish the game ball from a distractor such as the golf or ping-pong ball. This sweep had no falls, so the cost of a bad estimate showed up as lost time and as timeouts.

Check the pipeline in this order; hover each step. We stop at the first check that fails.

````{only} html

```{raw} html
<figure>
  <iframe class="interactive-learning-diagram" src="../_static/interactive/failure-checks.html" title="Three failure checks in order: is there a detector box, is the range right, is the estimate fresh, then fix the stage that failed. Hover or focus a step to see what to compare." loading="lazy" style="display:block; width:100%; height:354px; border:0;"></iframe>
  <figcaption>Check detection, position, and timing to find the source of the failure.</figcaption>
</figure>
```

````

````{only} not html
```{figure} images/08-failure-checks.svg
:alt: Three checks in order, then a fix. First, is there a detector box on the image? Second, is the range right, comparing /ball_estimate with ground truth using the camera pitch from TF? Third, is the estimate fresh, comparing its stamp with /clock? Then fix the stage that failed: the detector, the ray cast or the timing.
:width: 100%

Check detection, position, and timing to find the source of the failure.
```
````

## Faults to Try

### Wrong Camera Pitch

Next, we deliberately break one number in the perception node. We tell the ray cast that the head camera points 5 degrees further down than the TF says (the clip uses 5; the table below also has 3). Then we run the detector game again and compare `/ball_estimate` with ground truth.

**Predict:** The camera pitch is 5 degrees off. Will the detector still find the ball? Will the position estimate be too near, too far or still right, and does the error depend on distance?

![The Isaac Sim chase view of the Microduck walking toward a blue ball. A caption bar at the lower left first shows the launch command with pitch_offset_deg:=5, then says the box stays on the ball but /ball_estimate lands short. An inset at the top right shows the head camera, with a box on the ball whenever the ball is in view.](videos/08-fault-camera-pitch.mp4)

We can watch this clip instead of rerunning the game.

:::{dropdown} Try it yourself
1. Start the SIL game as in the earlier steps of this lesson, with `perception:=detector`.
2. Add `pitch_offset_deg:=5` and `check_out:=check_pitch5.json`. The argument defaults to `0`, so a normal run is unchanged.
3. Let the run finish. Open the JSON and print the `estimates` list for the ball. Each entry has `t`, `range`, `err` and `along`. Negative `along` means the estimate is nearer than the real ball.
4. Run again without `pitch_offset_deg` and print the same list. Compare the `err` at ranges near 0.6, 1.0 and 1.4 m.
5. In the Isaac Sim chase view, compare the box in the head-camera inset with the ball.
:::

:::{dropdown} Answer
We walk the three checks in order.

**Detection** passes. The head-camera inset shows a box on the ball whenever the ball is in view. Nothing is wrong with the detector.

**Position** fails. With extra pitch, the estimate is always nearer than the ball, and the error is far larger than with no fault at every range. The table has the median error by range for seed 2. The error is largest in the farthest band because a ray close to the horizon is very sensitive to its angle. The clip shows one example.

| pitch_offset_deg | reason | sim_s | kicks | 0.4–0.8 m | 0.8–1.2 m | 1.2–1.6 m |
|---:|:---|---:|---:|---:|---:|---:|
| 0 | delivered | 14.26 | 1 | 0.017 | 0.037 | 0.028 |
| 3 | timeout | 140.0 | 2 | 0.284 | 0.194 | 0.370 |
| 5 | timeout | 140.0 | 0 | 0.163 | 0.251 | 0.541 |

The last three columns are the median ball-position error in meters.

**Timing** needs no check. The estimates are fresh, but the position is already wrong.

The game pays for it. With no fault, seed 2 delivered after one kick. With either fault, it timed out. The duck aims at the nearer, wrong point, so it is never where the ball is.

Do not read much into the 0° row's time: it differs from the sweep's seed-2 row only because small timing differences change a run.
:::

The error grows with range, and it points the same way every time. That signature separates a pitch fault from a bad detector, which gives missing or jumping boxes. The cure is in the geometry, so we compare the TF pitch with the camera mount before we touch the detector.

**Workflow tie:** This is the SIL check order from earlier in the lesson. We rule out detection, find the failure at position and never reach timing. The fix is to correct the pitch in the TF, then rerun the same seed and see the error return to a few centimeters.

In Isaac Sim, ground truth tells us the estimate is wrong, by how much and at what range. On the real duck, we would only see missed kicks and have no way to tell a bad pitch from a bad detector.

## Practice

### Challenge

Update `ball_game` so it rejects a new ball estimate that is far from the last known position, unless the camera can see the old position and the ball is no longer there.

Then rerun the seeds that fell or timed out in your detector sweep. **To pass the challenge, none of those runs should end in a fall.**

### Check Your Understanding

In your successful deliveries, a share of the ball estimates were more than 0.5 m away from the true position (`trace_losses.py` counts them). How could the game still deliver the ball? Look at `on_ball()` in `ball_game.py`.

:::{dropdown} Answer
`ball_game` doesn't immediately trust a large change in the estimated ball position. If a new estimate is more than 0.4 m from the current one, it needs three consistent frames before accepting the change. It also ignores the new estimate unless the camera should be able to see the old position. These checks prevent a single incorrect detection from moving the game's believed ball position.
:::

## Key Takeaways

- Evaluate a detector by how well the full game performs on the same seeds used for ground-truth testing.
- To understand a failed run, trace the game's decisions back to the perception estimates that influenced them.

## Go Further

- Try the randomized-lighting or fixed-lighting detector from [Generating Synthetic Data for Perception in Isaac Sim](../generating-synthetic-data-for-perception-in-isaac-sim/index.md). Copy its model into `models/`, launch with `model:=randomized_lighting` or `model:=fixed_lighting`, and compare the results tables.
