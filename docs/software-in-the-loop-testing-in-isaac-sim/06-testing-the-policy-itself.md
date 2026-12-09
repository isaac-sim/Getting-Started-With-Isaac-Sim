---

pager-prev: 03-walking-with-a-learned-policy

pager-next: 07-the-ball-game-as-a-sil-test

---

# Testing the Policy Itself

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

The walking policy does well on the playroom floor, but a real home has other floors. Polished kitchen tiles are slicker, and a fall near a staircase could be dangerous. Before we trust the policy there, we need a test that can say yes or no.

**Predict:** Can the duck walk 30 seconds at 0.25 m/s on a floor much slicker than anything it trained on?

:::{dropdown} Answer

Yes, down to a floor with less than half the lowest friction it trained on. Below that, it stays upright at 0.25 m/s but covers far less ground than we asked for. A test with a clear pass rule is what lets us see where that line falls.

:::

## Inside and Outside the Training Range

Training varied several physical properties at once. This walker saw foot friction between 0.5 and 1.3, body mass within about 15% of nominal, and random pushes in every episode. Floors inside that friction range are the ones we expect it to handle, although training guarantees nothing. It tells us nothing at all about floors outside the range.

```{figure} images/06-training-range.svg
:alt: A number line of friction from 0 to 1.4. A green band from 0.5 to 1.3 marks the friction randomized in training. The test floors at 1.3 and 1.0 sit inside the band. The floors at 0.4, 0.2, 0.1, 0.06 and 0.02 sit below it, where training never sampled a floor.
:width: 100%

Foot friction in training against the floors we test on.

```

We will test across the range and beyond it, on floors from 1.3 down to 0.02. We will also vary the speed we command. The result is a map of where the policy works, not a single number.

## Decide What Counts as a Pass

A test needs a pass rule before it runs. If we choose the rule after seeing the numbers, we can make any result look good. Our rule has two parts, and both come from simulator ground truth.

- **The duck stays upright for the whole 30 s walk.** We count a fall when the trunk tilts past 60 degrees or its height drops under 6 cm.
- **It walks at least 80% of the commanded speed.** We average its forward speed after the first 5 s, which skips the start-up.

The 80% margin is our judgment call. A team with a tighter schedule might accept 60%, and a team with a stricter one might want 95%. The page that follows is only as strong as this line, so we state it with every result.

## Run the Sweep

A sweep runs one walk for every combination of speed, friction, and seed. Each combination needs a fresh runner, because the runner keeps its first timestamp and its last action. Two scripts do the restarts for us: one for each terminal.

The `sim_demo.py` script has a walking test. With `--walk-test`, the duck starts on an open 60 m floor, which leaves room for 30 s without reaching a wall. The sweep sets `--friction` for the floor and `--seed` for the starting heading and pose. We use three seeds per cell here.

1. In the Isaac ROS terminal, from the course folder, start [`sweep_runner.sh`](../../course-files/sil/sweep_runner.sh). It waits, then starts a fresh `microduck_runner` at the right speed for each walk:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/microduck/sil
   ./sweep_runner.sh
   ```

2. In the Sim terminal, from the Isaac Sim folder, start [`sweep_sim.sh`](../../course-files/sil/sweep_sim.sh). It takes the speeds, the frictions, and the seeds:

   ```{code-block} bash
   :class: copy-code run-code

   ~/microduck/sil/sweep_sim.sh "0.25" "1.0 0.2 0.1 0.06" "1 2 3"
   ```

   The twelve walks take about ten minutes. Each walk prints a one-line verdict when it ends.

3. When the sweep ends, the script says so. If you stop it early, press Ctrl+C in both terminals. Then, in the Sim terminal, print every verdict at once:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/microduck/sil
   python3 walk_verdict.py runs/vx*/result.json
   ```

**Check:** The script [`walk_verdict.py`](../../course-files/sil/walk_verdict.py) prints one row per walk. Floor 1.0 and floor 0.2 should pass in all three seeds. Floors 0.1 and 0.06 should fail as **too slow**, not as a fall. Small differences between machines can shift the speeds a little, but not those four outcomes.

## Read the Verdicts

Each row gives the command, the friction, the seed, when the duck fell (`None` if it did not), its average speed after 5 s, and the verdict. Two columns need a closer look: `implied m` and `true m`.

`implied m` is the distance the command says the duck walks in the 25 s after the start-up. It is the command times 25. `true m` is how far the simulator says the trunk really went in the same time. The next chart compares them, floor by floor, at a command of 0.25 m/s.

```{raw} html
:file: ../_includes/charts/06-belief-truth.html
```

The duck cannot see this gap. It senses its joints and its body tilt, and the command tells it where to go. A foot that slips does not change what the policy reads, so it keeps stepping as though it were making progress. The dashed line is what the policy thinks happened. The bars are what happened.

This check works only in simulation. In the simulator we can read the trunk position directly. A real robot has no ground truth, so on hardware we need an outside measurement to make the same comparison.

## Map the Operating Envelope

We ran the full grid ahead of time: seven floors and four speed commands, with five seeds in each cell. That is 140 walks. Each cell shows how many of its five walks passed.

```{raw} html
:file: ../_includes/charts/06-envelope.html
```

Three things stand out.

- **The middle is solid.** On floors from 1.0 down to 0.2, every walk passed at every speed we tried. Floor 0.2 is below the training range, so training did not promise this.
- **The slick edge shrinks the envelope.** On floor 0.1, only the slowest command passed. On floors 0.06 and 0.02, none did. At a gentle command these walks stayed upright and fell short. At fast commands the duck fell.
- **The sticky edge is not safe either.** Floor 1.3 sits inside the training range, and it was the only floor above 1.0 that we ran. Some walks there fell at every command above the slowest.

The last point is easy to miss. We expected the risk to grow as the floor got slicker, and it did. But the grippiest floor in the range was not the safest.

The raw results are in [`envelope_runs.csv`](../../course-files/sil/results/envelope_runs.csv), built by [`collect_envelope.py`](../../course-files/sil/collect_envelope.py) from the `result.json` and `trace.json` files of the 140 walks. [`make_envelope_chart.py`](../../course-files/sil/make_envelope_chart.py) draws both charts from that CSV.

A useful conclusion names its conditions. For example: "In Isaac Sim with PhysX, with `duck_walk.onnx` and `vel_delay` 1, on an open floor, the duck passed every walk at commands from 0.15 to 0.40 m/s on floors from 1.0 down to 0.2. It passed only the slowest command at 0.1, and none on floors below that. At 1.3, some walks fell." Without those details, a reader cannot tell whether the result applies to another floor.

## Where It Fails

The map says where the policy fails. This clip shows what a failure looks like. Both walks use the same policy, and the same command of 0.40 m/s. Only the floor differs.

![Two views of the Microduck walking on an open floor side by side. On the left, on a floor with friction 1.0, the duck walks steadily and the simulator's measured distance keeps close to the distance the command implies. On the right, on a floor with friction 0.06, the duck's feet slip, it falls after about six seconds, and the measured distance stays under half a meter while the command implies about four meters.](videos/06-slick-floor-fall.mp4)

The two readouts under each view are the same pair as in the chart: what the command says, and what the simulator measures. On the grippy floor they stay together. On the slick floor they split early, and they never come back together.

## Practice

### Challenge

Pick one floor from the map. Find the highest speed command at which all three of your seeded walks pass the rule above. Then write one sentence that states your conclusion and the conditions it holds under. Submit the sentence and the `result.json` files behind it.

There is no single right floor or speed. A good answer chooses a cell where the map is close to a boundary, and its sentence would let someone else repeat the test.

### Check Your Understanding

Which other condition would you test before trusting this policy on a carpet?

:::{dropdown} Answer

Carpet compresses underfoot, unlike the rigid simulated floor, so friction alone does not describe it. The next test should simulate a soft or uneven surface. Higher friction deserves a check too, since carpet can grip harder than any floor we used.

:::

## Key Takeaways

- Write the pass rule before the test runs, and state it with every result. The line is a choice, and a different line gives a different map.

- Test both inside and outside the training range, and on both sides of it. This policy handled floors well below the range, lost speed on very slick ones, and fell on some of the grippiest.

- Compare what the policy believes with what the simulator measures. The duck does not feel its feet slip, so only ground truth shows the gap. Real hardware has no ground truth, so plan an outside measurement.

- State the exact conditions behind every conclusion: the engine, the floor, the command, the seeds, and the rule.

## Go Further

- Add a payload. Training varied body mass by about 15%, so test a load well beyond that and see where the envelope shrinks. The walk test has no payload option yet, so you would add one to `sim_demo.py`.

- Add a push. Training applied random pushes, so a shove during a walk tests the same ability directly.

- Add a slope. The training floors were flat, so a gentle incline is a condition the policy never saw.

- Retrain with a different friction range in [Getting Started with Isaac Lab](https://isaac-sim.github.io/IsaacLab/main/source/setup/quickstart.html) and run the same sweep again.

- Run the walks in Newton. The policy was trained in PhysX, the physics engine the course uses. The walk test takes `--engine newton`, so repeat a walk with that flag added, then compare the `result.json` files with the PhysX runs. If a Newton run stops at the start with an `xformOp:translate` error, run it again.

  :::{dropdown} What we saw

  The Newton table has the same columns as the PhysX one. The duck walked more slowly than in PhysX at the same command. Its speed also did not change as the friction dropped, unlike in PhysX, where the slickest floors slowed it. That suggests the `--friction` setting has little effect on the foot contact in this engine, so these runs show how the policy copes with a different engine and say little about slippery floors. The table lists the Newton walks, built from the same CSV.

  ```{include} ../_includes/tables/06-engine-table.md
  ```

  :::
