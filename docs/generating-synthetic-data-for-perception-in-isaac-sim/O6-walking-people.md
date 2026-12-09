---
pager-prev: O5-how-close-is-the-sim-camera
pager-next: O7-captioning-frames-with-a-vlm
---

# Walking People

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

On this page we'll render 75 frames of a walking character and score the person detector on them, because the ball game's target is a person.

The detectors only saw static characters standing still in a T-pose, arms straight out to the sides. A person walking across the playroom looks different. The arms and legs are in other positions, and sometimes only part of the body is in view.

**Predict:** Does the random-light detector's person recall drop on walking characters?


![The head camera's view of a walking construction-worker character crossing the playroom about 2 m ahead of the duck, with a green labeled box and an orange detector box around the person and the ball at the bottom edge](images/O6-walking-person.jpg)

## Animated Characters

[Isaac Sim Replicator Agent](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/action_and_event_data_generation/tutorial_replicator_agent.html) (`isaacsim.replicator.agent.core`) is the full tool for crowds of characters that walk routes. For one character we use a small script instead. It sends the character back and forth over a navigation mesh, the walkable area the character plans its paths on.

## Render and Score

Before it renders, the script switches off physics on the room's objects, so nothing pushes the walker around. It adds a plain walking surface just under the playroom floor and bakes the navigation mesh over that surface. Then it sends the character back and forth across the duck's view and saves a labeled frame at each step.

1. Render 75 labeled frames of a character walking back and forth 1.4–2.2 m ahead of the duck, from the Isaac Sim folder:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/isaacsim
   ./python.sh ~/microduck/synthetic-data/scripts/render_walkers.py --scene ~/microduck/synthetic-data/playroom_sdg.usda --out ~/microduck/synthetic-data/datasets/walkers --n 75
   ```

2. Open a few frames in `~/microduck/synthetic-data/datasets/walkers/images`. The walker should appear in different places and poses.

3. Score the random-light detector (`A`) and the duck's detector on the walking frames and on the held-out set. Each output line shows ball and person scores, and we read only the person recall:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/microduck/synthetic-data
   venv/bin/python scripts/evaluate.py --data datasets/walkers datasets/held_out --model randomized=models/duck_ball_person_randomized_lighting.onnx duck=models/duck_ball_person.onnx
   ```

**Check:** Compare person recall on the `walkers` lines with the `test` lines, which are the held-out set. Expect about 0.90 for the random-light detector (held-out 0.99) and 0.87 for the duck's detector (held-out 0.99), on 68 person boxes.

:::{dropdown} Answer to the Predict
By about nine points. The random-light detector's person recall goes from 0.99 on the held-out set to 0.90 on the walking frames.
:::

Most of the misses are people cut off at the image edge, with only legs or feet showing. A person 1.4–2.2 m away is taller than the camera's 37° vertical view, and 48 of the 68 boxes touch an edge.

## Practice

### Check Your Understanding

In the ball game the person is the target. Which error costs more, a missed person or a misplaced one?

:::{dropdown} Answer
A misplaced person costs more than a missed one. The game remembers where the person stood, but a wrong position sends the kick the wrong way. A walker taken for the target does exactly that.
:::

## Key Takeaways

- Test the person class on the poses the robot will actually meet.
- Check how much of the person is in view, not just the pose.

## If the Walker Doesn't Walk

The playroom floor downloads from the network, so it can still be missing when the mesh is built. Then the script stops with `NavMesh doesn't cover the crossing area`. Run the render command again.
