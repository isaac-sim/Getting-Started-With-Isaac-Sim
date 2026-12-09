---

pager-prev: 06-testing-the-policy-itself

pager-next: 08-swapping-in-perception

---

# The Ball Game as a SIL Test

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

The duck's kicking policy cannot see the ball. Before each kick, another part of the software must position the duck correctly.

**Predict:** Which part of the software decides where the duck should stand before kicking?

:::{dropdown} Answer

The `ball_game` behavior node makes that decision. It uses the ball's and person's positions to calculate where the duck should stand.

:::

![The colored Microduck, small at the left of the playroom, walks to the blue ball, lines up and kicks it toward the standing person on the right. The ball rolls across the mat and stops at the person's feet. An inset at the top right shows the head camera, with an orange box on the ball and a cyan box on the person's legs. The brown ball in the foreground is a toy in the scene and isn't part of the game.](videos/00-ball-game-hero.mp4)


## Coordinating the Game with a Behavior Node

`ball_game` is a simple state machine that coordinates the duck's actions. It receives estimated positions for the ball and person from `/ball_estimate` and `/person_estimate`, then publishes movement commands to `/cmd_vel` and selects a policy through `/policy_select`.

After a 1 s **settle**, it moves through six states. Hover over or tap each state in the diagram to see what it does.

````{only} html

```{raw} html
<figure>
  <iframe class="interactive-learning-diagram" src="../_static/interactive/ball-game-states.html" title="The states of ball_game: approach, align, nudge, line_up, kick and wait. Hover over or select a state to see what it does, or an arrow to see what moves the game on." loading="lazy" style="display:block; width:100%; height:326px; border:0;"></iframe>
  <figcaption><code>ball_game</code>'s states and what moves it from one to the next.</figcaption>
</figure>
```

````

````{only} not html

```{figure} images/07-game-states.svg
:alt: approach goes to align when the duck reaches the staging point. From align, the game goes to nudge when the duck is far from the person, or to line_up within `kick_dist` (4 m) of the person. nudge goes to wait. line_up goes to kick when the ball is in the kick window, and kick goes to wait when the kick is done. From wait, if the ball has stopped but is not delivered, the game goes back to approach. The walking policy runs in every state except kick, where policy_runner runs the kick_left or kick_right policy.
:width: 100%

`ball_game`'s states and what moves it from one to the next.

```

````

The movement commands are designed around the walking policy's capabilities. The duck walks at the `walk_vx` speed in `ball_game`'s parameters and turns in place when its target is more than approximately 35° away from its current heading.

If `ball_game` receives no ball estimate for 0.5 seconds when the ball should be visible, it considers the ball lost. The duck then turns toward the ball's last known position until it sees the ball again. A ball position that has gone 6 s without a fresh sighting is dropped as a ghost, and while the ball is lost and close, the duck backs up first so the ball comes back into the camera's view. This recovery behavior is not a separate state in the diagram: it temporarily overrides the current state's movement command.

The launch file starts every node in the loop. Perception begins in ground-truth mode, `perception:=gt`, which takes the positions straight from the simulator and publishes them on the same topics a detector would. For walking we use `duck_walk.onnx`. The kick policy, `kick_right.onnx`, was trained in PhysX on a ball-kick task and takes the same 61 observations as the walker, so the runner feeds both policies the same way. The two are a matched pair: the walker leaves the duck in the stance the kick expects. `delivery_check.py` then scores the game from ground truth.

## Run a Single Game

1. In the Sim terminal, from the Isaac Sim folder, start seed 2. `--out` is the folder where the simulation writes its result:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/isaacsim
   ./python.sh ~/microduck/sil/sim_demo.py --scene ~/microduck/sil/sil-02-start.usda \
     --seed 2 --out ~/microduck/sil/runs/gt_2
   ```

2. In the Isaac ROS terminal, in the course folder, launch the nodes. The simulation waits for the runner, and starts playing once the launch is up:

   ```{code-block} bash
   :class: copy-code run-code

   ros2 launch duck_demo duck_demo.launch.py perception:=gt check_out:=$PWD/runs/gt_2.json
   ```

3. In the ROS terminal, watch the game's state:

   ```{code-block} bash
   :class: copy-code run-code

   ros2 topic echo /ball_game/state --field data
   ```

Each message is a JSON line containing the current `state`, the issued `cmd`, and the estimated positions of the duck, ball, and person.

**Check:** `state` goes from `settle` to `approach` and on to `line_up`, `kick` and `done`. The launch output has a `RESULT` line that reads `"reason": "delivered"`. The launch and the simulation both close a few seconds later.

The launch output may also have `TF_OLD_DATA` warnings from `ball_game` and `perception`. They don't change the result, so you can ignore them.

Here is a top view of one run of the same seed. The duck walks almost straight to its staging point, then lines up and kicks once.

![Top view of one ground-truth game, seed 2. The duck's path runs in a nearly straight line from its start to just behind the ball's start, where it kicks. After one kick, the ball rolls on and comes to rest inside the shaded 0.5 m delivery circle around the person](images/07-run-top-view.png)

## Position the Ball in the Kick Window

Why is precise alignment necessary? The kicking policies cannot see the ball, and each runs for a fixed duration. The ball must therefore be correctly positioned before a kick begins. In **line_up**, `ball_game` takes small steps until the ball's center is 0.115 m ahead of the duck and 0.042 m to the side of the kicking foot. Once the duck stands still, it checks the green window around that point. If the ball is inside, it kicks, and if it isn't, the duck lines up again.

```{figure} images/07-kick-window.svg
:alt: A top view of the duck's feet, with a dot between them for the duck's origin. The 120 mm ball sits 0.115 m ahead of that dot and 0.042 m to the right, in front of the right foot. A small green rectangle around the ball's center marks the kick window, 0.045 m forward and back and 0.05 m to either side. If the ball's center is in the window after line_up, ball_game kicks. If not, it lines up again. A left-foot kick mirrors this to the left.
:width: 100%

Where `line_up` puts the 120 mm ball before a right-foot kick.

```

The kick policy was trained with a 120 mm ball starting 0.115 m ahead of the duck's origin, which is the course ball's size. `ball_game` keeps that gap between the foot and the back of the ball. A smaller ball's center therefore sits nearer: `kick_x` is the gap plus the ball's radius.

A kick pushes the ball a little toward the kicking foot's side. The line-up therefore aims about 6° the other way (`kick_aim_deg`). We chose the offset by measuring the ball's exit direction over many kicks. With it, the typical kick leaves the foot within a few degrees of the line to the person.

This clip shows seed 2. The duck is the small figure at the left, and the brown ball in the foreground is a toy in the scene. The first caption names the `align` and `line_up` stages. In `align` the duck turns to face along the line from the ball to the person, which puts the ball ahead of it; in `line_up` it takes small steps up to the ball.

![The duck stands behind the blue ball, facing along the line from the ball to the person. Captions follow the game: align, then line_up as the duck takes small steps up to the ball, then kick as ball_game switches to the kick_right policy, and wait as the ball rolls across the mat toward the person's feet](videos/07-line-up-kick.mp4)

## Switch Between Walking and Kicking Policies

When `ball_game` decides to kick, it publishes `kick_left` or `kick_right` on `/policy_select` and sends a zero `/cmd_vel`. At its next tick, `policy_runner` switches to the kick policy, `kick_right.onnx`, mirrored for a left-foot kick. After 1 s, `ball_game` publishes `walk` and moves to **wait**, and the runner switches back.

```{figure} images/07-policy-switch.svg
:alt: Two lanes over time. In the top lane, ball_game moves from line_up to kick and publishes kick_right on /policy_select. It holds the kick state on its own 1.0 s timer, then publishes walk and moves to wait. In the bottom lane, policy_runner ticks at 50 Hz and switches from the walking policy to the kick_right policy and back at its next tick each time the name changes.
:width: 100%

`ball_game` times the kick, and the runner follows the name on `/policy_select`.

```

## Evaluate the Delivery

`delivery_check.py` is a test tool, so it reads ground truth from the simulator and ignores the robot's own estimates. It ends the run with one of four reasons:

- **delivered:** the ball has been still (below 0.02 m/s) for 1 s within 0.5 m of the person.

- **fell:** the duck's trunk tipped more than 60° from upright.

- **gave_up:** `ball_game` used its eight kicks.

- **timeout:** 140 s of sim time passed.

It writes the result to the `check_out` file. Next to `sim_s`, the sim time when the run ended, the file has `fell_at`, `ball_to_person_m`, the game's last state and kick count, and a timeline of the game's state every 0.5 s.

## Run Ten Seeded Games

A single game tests only one starting arrangement. In another run, the duck and ball may begin in very different positions. To cover more starts we use a **seeded sweep**, which plays the game from several random starts, each fixed by a seed number. We can then compare two versions of the software on the same starts.

A seed reproduces the starting positions, but it does not guarantee the same outcome. Because the ROS 2 nodes run as separate processes, small differences in message timing can change how a game unfolds.

For each seed, `sim_demo.py` places the duck 0.5 to 1.2 m behind the middle of the room, facing up to 90° either way. The ball goes up to 0.8 m past the middle, at least 1 m from the person. Both stay within 0.45 m of the room's center line.

1. In the Isaac ROS terminal, in the course folder, start a loop that launches the nodes once per seed. Each launch ends on its own 2 s after `delivery_check.py` writes its result.

   ```{code-block} bash
   :class: copy-code run-code

   for s in 0 1 2 3 4 5 6 7 8 9; do
     ros2 launch duck_demo duck_demo.launch.py perception:=gt check_out:=$PWD/runs/gt_$s.json
     sleep 5
   done
   ```

2. In the Sim terminal, from the Isaac Sim folder, run the same seeds one after the other:

   ```{code-block} bash
   :class: copy-code run-code

   for s in 0 1 2 3 4 5 6 7 8 9; do
     ./python.sh ~/microduck/sil/sim_demo.py --scene ~/microduck/sil/sil-02-start.usda \
       --seed $s --out ~/microduck/sil/runs/gt_$s
   done
   ```

   Each game runs up to 140 s of simulated time, plus Isaac Sim's start-up, so the ten can take half an hour or more.

3. When both loops finish, print the table in the Isaac ROS terminal:

   ```{code-block} bash
   :class: copy-code run-code

   python3 sweep_table.py runs/gt_?.json
   ```

**Check:** You get one row per seed and a last line that counts deliveries and falls.

The sweep passes when at least 7 of the 10 games deliver the ball. A fall also fails a game, so we read the `falls` count too. Here is an example sweep. Your table may not match it row for row, because small timing differences add up over a game. A seed that delivered here can fail in your sweep, or the other way round.

![Bar chart of 10 seeded ball games over ROS 2 with ground-truth perception: the ball's final distance from the person for each seed, against a dashed 0.5 m pass line. Every bar is green and ends below the line, with the number of kicks printed inside. The chart's title gives the delivered and fall counts](images/07-games-10-seeds.png)

```{code-block} text
:class: terminal-output

seed     reason   sim_s  fell_at     state  kicks  ball_to_person_m
   ...
   8  delivered   25.54     None      done      1              0.44
   9  delivered   42.68     None      done      2             0.451
delivered 10/10, falls 0, median sim_s of deliveries 26.18
```

## Investigate Slow and Failed Runs

The `state` column says where each run ended, and the `kicks` column says how many kicks it took. If your sweep has no failed rows, look at the slow ones. The games with two kicks take noticeably longer than the one-kick games. After the first kick, the ball stopped a little outside the 0.5 m circle, and the duck had to walk around it, align and line up again. Nothing went wrong, but the first kick fell short.

To see it yourself, read the timeline in `runs/gt_5.json`. Every 0.5 s it holds the game's state, its command and where it believes the duck and the ball are. Find the second `approach` and compare the ball's position before and after the first kick.

When a run does fail, read its timeline the same way: find the last state it reached and what the duck was commanded to do there.

## Practice

### Challenge

Play the same ten seeds with a 70 mm ball. Add `--ball 70` to the simulation loop and `ball_radius:=0.035` to the launch. The kick was trained with the bigger ball, so predict first: will the smaller ball behave the same way? Set your own pass mark before you run, and compare the table with the 120 mm one.

:::{dropdown} Example result

The 70 mm sweep still passed the mark, with a lower delivery count and fewer clean first kicks than the 120 mm sweep.

```{code-block} text
:class: terminal-output

seed     reason   sim_s  fell_at     state  kicks  ball_to_person_m
   0  delivered   20.34     None      done      1             0.274
   1  delivered   28.88     None      done      1             0.348
   2  delivered   16.08     None      done      1             0.491
   3  delivered   18.66     None      done      1             0.471
   4  delivered   14.86     None      done      1             0.177
   5  delivered   46.54     None      done      2             0.462
   6  delivered   80.98     None      done      3             0.314
   7  delivered   21.86     None      done      1             0.353
   8  delivered   21.22     None      done      1             0.206
   9    timeout   140.0     None     align      2             1.069
delivered 9/10, falls 0, median sim_s of deliveries 21.22
```

The falls column counts the falls. The one miss is a timeout in `align`. The duck stood and turned for most of the run while the ball sat far from the person. Seed 6 shows the other pattern: it delivered, but only after three kicks.

With only ten seeds, one delivery more or less is too small a gap to read much into, and reruns can move individual seeds.

:::

### Check Your Understanding

1. The sweep says every game delivered. What else would you want before you trust the game on the real duck?

   :::{dropdown} Answer

   A sweep with the detector in place of ground truth. This sweep took the ball's and the person's positions straight from the simulator, which the real duck doesn't have.

   :::

2. Why does the game still need `perception` in ground-truth mode for this lesson, when the real duck has no ground truth?

   :::{dropdown} Answer

   Ground truth takes perception out of the test, so a failed run points at the game's own behavior. With those seeds as a baseline, a seed that delivers on ground truth and fails with the detector can be blamed on the detector.

   :::

## Key Takeaways

- The kick policy can't see the ball, so `ball_game` has to put the ball in the kick window before each kick.

- Score a behavior on many seeded starts, and read the state each failed run ended in.

## Go Further

- Train a kick that reads the ball's position, in [Getting Started with Isaac Lab](https://isaac-sim.github.io/IsaacLab/main/source/setup/quickstart.html).
