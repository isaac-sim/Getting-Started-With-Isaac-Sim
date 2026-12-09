---
pager-prev: 02-your-first-dataset-of-the-ball
pager-next: 04-inspecting-coverage-and-splitting
---

# Closing the Gap With Randomization

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

Our script renders the playroom the same way every time: one light, one floor, one set of toys. Suppose we render 500 frames. They all look like one afternoon in one room, so a detector trained on them learns that specific room configuration. The real playroom will differ from it in many small ways. We counter that with **domain randomization**: varying the scene on purpose, so the detector can't depend on one room.

The **sim-to-real gap** is the drop in performance when the detector moves from rendered frames to the real camera. The rendered frames are our source domain, and the duck's playroom is the target domain. The more of the target our frames cover, the better the detector can transfer.

**Predict:** How would you configure or change your data to work well in the real world?

:::{dropdown} Answer

We vary what the real playroom varies: floor, light, toys and camera height. We shouldn't assume the detector will just work on the real camera, so we measure what each change buys on rendered test sets. The sections below show each range.

:::

![A grid of 30 randomized playroom frames from the head camera, each with a different floor, wall color, light, ball and toy layout; ball boxes in orange and person boxes in blue](images/03b-randomized-contact-sheet.jpg)

Across the tiles, look at the floor, the light and the toys. Each one changes from frame to frame.

We use the course files from [One-Time Setup](00-before-you-start.md), including `scripts/generate.py` and `playroom_sdg.usda`.

## Two Gaps

A detector that performs well in Isaac Sim may not necessarily perform well in the real world. If we see that there are issues transferring the detector to the real camera, we would need to make targeted tests to see which sim-to-real gap is causing issues, and adjust our data mixture accordingly.

![Three head-camera frames side by side. Left, a held-out test frame in normal light. Middle, the same frame darkened, warmed and blurred to show the kind of change the shifted set makes. Right, an actual frame from the shifted set (rendered, like all the sets), dim and warm on a dark floor the detectors never trained on](images/03a-held-out-vs-shifted.jpg)

We sort each difference between rendered and real frames into a gap. We use two kinds of gap here, sensing and modeling.

For each gap we have two levers: teach the detector to handle the variation by randomizing it, or make the simulation closer to the real setup, for example by tuning the sim camera. This page uses randomization.

The **sensing gap** is the difference between the camera and lighting we simulate and the real ones. The playroom's evening lamp, for example, is warmer and dimmer than any light in a detector's training frames. A real camera module also adds noise and exposure changes, and the head blurs the image as the duck walks. The optional *How Close Is the Sim Camera?* page measures what noise costs.

The **modeling gap** is the difference between our scene description and the real scene. Some toys, people and balls are missing. Our labels differ too: a box covers only the visible part of a ball, but a person might box the whole ball.

Two of the course's detectors differ only in lighting. The **random-light detector** trained with randomized lighting. The **fixed-light detector** trained with one white light. Their layouts and settings match, so a gap on the shifted set points at the light.

## Sort the Frames

Here are six differences between the rendered frames and a phone video shot from the duck's height.

1. Name the gap for each:
   1. The real floor's rug has a deep pile, but the rendered rug is flat.
   2. Real frames are grainy under the evening lamp.
   3. A toy dinosaur in the real room isn't in any rendered frame.
   4. Our label box on a half-hidden ball is cut at the toy's edge, but a person labeling real frames might box the whole ball.
   5. Real frames smear sideways when the duck turns.
   6. The real room's window light is blue in the morning, but every rendered frame is white.
2. For each, say whether a randomizer could cover it.

**Check:** Compare your answers with these.

:::{dropdown} Answer
1. Modeling: the scene lacks a deep-pile rug. Randomizing floor materials adds other floor looks, but only a deep-pile rug asset would cover this one.
2. Sensing: add noise (the *How Close Is the Sim Camera?* page).
3. Modeling: add more toy assets as distractors.
4. Modeling: decide on one box rule (visible part or whole object) and apply it to both sets. No randomizer fixes it.
5. Sensing: motion blur during rendering (the shifted set uses it on 50% of frames, with a strength set from how fast the head moves while walking).
6. Sensing: randomize color temperature (the random-light detector's lighting does).
:::

(ranges-duck-world)=
## Ranges From the Duck's World

With the gaps named, we choose each randomization range from the duck's world and then check that it shows up in the data. These are the ranges used for the detectors:

| Randomized item | Range |
|---|---|
| Balls per frame | 0–2 |
| Ball size | 40–120 mm, from a ping-pong ball up to our main ball |
| Ball colors | Nine colors, plus the SimReady golf and ping-pong balls |
| Ball distance | 0.2–3 m, log-uniform, out to roughly the playroom's far wall (about 2.8 m) |
| Toys | 4–12 scattered toys |
| Person | In about half the frames, 0.8–5 m away |
| Floors and wall colors | Choices from a fixed list |
| Lighting | Dome, sun and lamp, each with intensity and color-temperature ranges (in `scripts/ranges.json`) |
| Camera height | 0.17–0.23 m |
| Camera pitch | −2° to −25° |

The height range tops out near the standing head height of about 0.23 m (25 cm is a round figure) and reaches lower, so the detector also sees a lower camera. The duck's walking head pose (0.24 m, −6° ± 1.8°) sits just above the height range.

We sample distance log-uniformly, so near and far balls get similar numbers of frames. With uniform sampling, most balls would land beyond 1 m. Log-uniform puts as many balls between 0.2 and 0.77 m as between 0.77 and 3 m.

The scene also holds distractors: round look-alikes (the playroom's wooden ball and rings) that we include as unlabeled negatives. Unlabeled prims get no box, so the detector learns that they are not balls.

The table shows how often each look-alike got a false ball box, for a detector trained without them and for the duck's detector, `duck_ball_person.onnx`.

| Look-alike | Without look-alikes | With look-alikes |
|---|---|---|
| Wooden ball | 75% | 1.5% |
| Red ring | 30% | 2.3% |
| Yellow ring | 13% | 2.1% |

![Three test frames with the wooden ball and the red and yellow rings. Left, a detector trained without look-alikes draws false ball boxes on them (3, 3 and 2 per frame); right, the duck's detector draws none](images/03b-lookalike-toys.jpg)

The look-alikes had a small cost: more false balls on ordinary frames. On the 1,000-frame test set the duck's detector raises 43 false balls against the random-light detector's 25, and at the same number of false alarms its recall is 1.8 points lower.

## Add Randomizers

`generate.py` is the complete script. Each frame, it calls six randomizers in a fixed order (camera, balls, toys, person, floor, lighting), and each call in `randomize()` carries a `# STEP` comment.

1. In `randomize()`, read the call marked `# STEP 1` and its function `randomize_balls`: ball placement and size.
2. Read `# STEP 2`, `randomize_toys` and `randomize_person`: toys and the person.
3. Read `# STEP 3`, `randomize_camera`: camera height and pitch.
4. Read `# STEP 4`, `randomize_floor` and `randomize_lighting`.
5. Find `park()`. Unused objects go 5 m under the floor instead of being hidden.
6. Render 500 frames from the Isaac Sim folder, then read the stats from `~/microduck/synthetic-data`:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/isaacsim
   ./python.sh ~/microduck/synthetic-data/scripts/generate.py --seed 1 --n 500 --out seeded_500
   cd ~/microduck/synthetic-data
   venv/bin/python scripts/stats.py datasets/seeded_500
   venv/bin/python scripts/overlay.py datasets/seeded_500 --sheet 30
   ```

500 frames draw each range often enough to show coverage. Expect a few minutes.

**Check:** `datasets/seeded_500/overlay/contact_sheet.png` shows the first 30 frames, with floors, light, balls and toys changing from frame to frame, like the sheet at the top of this page.

![We run stats.py on seeded_500. It prints one row per parameter with its min, max, mean, configured range and coverage, then the count of each choice, and ends with No flags](videos/03-stats-no-flags.mp4)

**Check:** `stats.py` prints the min, max, mean and coverage of each parameter, and the count of each choice. It ends with `No flags`. Coverage is the share of a parameter's configured range that the draws spanned, from smallest to largest. `stats.py` prints a `FLAG` line when a number covers less than half its range, falls outside it, or never comes up.

`stats.py` catches logging mistakes too. If the script counted the look-alikes as toys, for example, it would flag toy counts above the 4–12 range.

`generate.py` builds the randomized scene from `playroom_sdg.usda` on every run and doesn't save it, so this lesson has no milestone file.

## Seeds and Random Streams

Randomized frames raise a new problem. Suppose a teammate asks for your frame 412 so they can debug a miss, and their render of it looks different from yours. Until the two renders match, you're not both looking at the same failure.

**Predict:** What has to be the same for frame 412 to come out identical?

:::{dropdown} Answer

The scene file, the script, the ranges, the seed, and the order and number of random draws in frame 412 all have to match. Each randomizer's stream is seeded from the seed, its name and the frame number, so the `--start` option can render frame 412 on its own.

:::

A **seed** fixes the sequence of random draws. The scene, the ranges and the script still decide what those draws turn into, so the same seed with different ranges or a different script gives different frames.

We also give each randomizer its own random stream. Lighting, for example, has a stream of its own, so changing it leaves the layouts from the other randomizers unchanged. That is how the two detectors saw identical layouts with different lighting.

## Render 100 Seeded Frames

We'll render a run, then re-render one frame of it on its own, as a teammate would with frame 412.

1. Render 100 frames with seed 7:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/isaacsim
   ./python.sh ~/microduck/synthetic-data/scripts/generate.py --seed 7 --n 100 --out seeded_100
   ```

2. Render frame 57 again on its own:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/isaacsim
   ./python.sh ~/microduck/synthetic-data/scripts/generate.py --seed 7 --start 57 --n 1 --out seeded_frame57
   ```

3. Compare the two:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/microduck/synthetic-data
   venv/bin/python scripts/diff_labels.py datasets/seeded_100 datasets/seeded_frame57
   ```

**Check:** `diff_labels.py` prints `0 of 1 frames differ`, and the two `params.jsonl` lines for frame 57 are the same. If the frames show gray floors or missing toys, see *If something doesn't look right* at the end of this page.

![Frame 0 of a seeded run beside frame 0 rendered on its own (an example pair from seed 1, so your frame 57 from seed 7 shows a different layout): the same floor, toys and balls, with the same ball boxes in both, and diff_labels.py reporting 0 of 1 frames differ](images/03-frame0-rerendered.jpg)

The two images look the same but differ slightly at the pixel level, because the RTX renderer's noise changes from run to run, mostly on carpet. That's why the check above reads labels and parameters.

## Swap Two Randomizers

We'll change one thing: the order of two randomizers, with the same seed. The `--swap-order` option calls the person randomizer before the toys randomizer.

**Predict:** Does frame 57 stay the same?

Re-render it and diff the labels against the earlier frame 57:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/isaacsim
   ./python.sh ~/microduck/synthetic-data/scripts/generate.py --seed 7 --start 57 --n 1 --swap-order --out seeded_swapped
   cd ~/microduck/synthetic-data
   venv/bin/python scripts/diff_labels.py datasets/seeded_frame57 datasets/seeded_swapped
   ```

:::{dropdown} Answer
Frame 57 stays the same, with 0 differences. Each randomizer draws from its own stream, seeded from the main seed, so the order of the calls doesn't change what each one draws. With one shared stream, the person randomizer would get the numbers the toys randomizer used to get, and every layout would change.

:::

## A Range That Never Fires

The file `ranges_lamp_bug.json` leaves the lamp off in every frame. We'll find the problem from the stats printout, without opening any images:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/isaacsim
   ./python.sh ~/microduck/synthetic-data/scripts/generate.py --seed 1 --n 100 --ranges ~/microduck/synthetic-data/scripts/ranges_lamp_bug.json --out lamp_bug
   cd ~/microduck/synthetic-data
   venv/bin/python scripts/stats.py datasets/lamp_bug --ranges scripts/ranges_lamp_bug.json
   ```

Start with the stats for each parameter, then the config range, then the code path that samples it.

:::{dropdown} Answer

The stats end with `FLAG lighting.lamp_on: 'True' never came up in 100 draws`, and the lamp's intensity and color were not drawn either. The config looks right, since the lamp's probability is 0.5. The code reads `lamp_on_prob`, though, while the config spells it `lamp_on_probability`. The script ignores the unknown key and uses its default of 0. Rename the key, or better, make the script stop on keys it doesn't know.

![Left: with ranges.json, 52 of the first 100 frames have the lamp on; with ranges_lamp_bug.json, none do. Right: the lamp intensity draws spread across 5,000 to 80,000 for the normal ranges, with no draws at all for the bugged file](images/03-lamp-never-fires.png)

:::

## Practice

### Challenge

Choose ranges for a ping-pong ball and justify each one. Write them into a copy of `scripts/ranges.json` and render with `--ranges` pointing at your copy. To pass, the stats stay inside your ranges and every ball gets a box.

:::{dropdown} Example answer

Fix the size at the real size, 40 mm (the SimReady asset is 38 mm), so there's no size range. At 40 mm it is below 16 px beyond about 1.3 m, so expect it to be the hardest ball. Use the same 0.2–3 m distance as the other balls, log-uniform, because the duck meets it wherever it rolls. The colors are white and orange, two common colors for ping-pong balls. Give it about the same probability as the golf ball so it doesn't crowd out the main ball.

The scene already holds a SimReady ping-pong ball (`/World/Balls/PingPong`, `class: ball`), and `ranges.json` lists it with 38 mm under `simready_diameter_mm`, so your copy only changes its numbers. Render 100 frames with your copy, run `stats.py` and `overlay.py`, and check that every visible ping-pong ball has a box.

:::

### Check Your Understanding

1. Which of the two gaps can't randomization fix, and what would?

   :::{dropdown} Answer

   The labeling part of the modeling gap. Randomization changes what the frames show and leaves the labeling alone. A labeling rule closes it, together with a check such as rendering the same layout twice and diffing the labels.

   :::

2. The real duck's camera blurs when it walks. Which gap is that, and how would you cover it in rendered data?

   :::{dropdown} Answer

   The sensing gap. Render motion blur on a share of the frames, as the shifted set does with 50%, and set its strength from how fast the head moves while walking.

   :::

3. Why log-uniform distance and not uniform?

   :::{dropdown} Answer

   With uniform distance from 0.2 to 3 m, most balls would land beyond 1 m. Near balls fill the frame and look the most different, so they would be rare. Log-uniform puts as many balls between 0.2 and 0.77 m as between 0.77 and 3 m.

   :::

4. Your robot will only ever work in one room. Would you still randomize the floor? Why?

   :::{dropdown} Answer

   We would still randomize it, within reason. Even in one room the floor changes: rugs move, and toys and socks cover it. Light also falls differently in the morning and evening, and rendered floors don't match the real one exactly. A detector that has seen several floors learns to look at the ball and ignore the floor behind it.

   :::

5. You want two datasets that differ only in lighting. What do you keep fixed, and how?

   :::{dropdown} Answer

   Keep the scene, the ranges for everything but lighting, the seed and the randomizer streams. Give lighting its own stream and change only its mode, such as `--lighting random` vs `--lighting fixed`. Then frame N has the same layout in both, which is how the random-light and fixed-light detectors were trained.

   :::

## Key Takeaways

- Name the gap before you pick the randomizer, since randomizing light does nothing for a missing toy.
- Give every range a reason from the robot's world, and check it in the stats output.
- Give each randomizer its own stream, so a frame comes out the same in any order the randomizers run.
- To compare two settings, such as lighting, give that setting its own random stream, so everything else stays identical.

## If something doesn't look right

**Re-rendered frames show gray floors or missing toys.** The SimReady assets hadn't downloaded yet. `generate.py` waits for them, and stops with a message if they don't arrive in 5 minutes. Render again once the assets have downloaded.

## Go Further

- The Go Further pages on Cosmos and NuRec introduce generated video and real captures.
- [Replicator randomizer reference](https://docs.omniverse.nvidia.com/extensions/latest/ext_replicator/randomizer_details.html) for the built-in randomizers our script doesn't use.
