---
pager-prev: 10-conclusion
---

# Following a Person

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

This lesson builds on the ball-game setup. You'll need the course files, your playroom, and the detector from [Swapping In Perception](08-swapping-in-perception.md).

In the ball game, the duck followed a stationary target. Following a person is harder: the person walks, pauses, and changes direction. The duck needs to maintain a safe distance and find the person again after every turn.

In this lesson, you'll test a duck following a walking person at roughly 0.8 m. You'll then score its performance using the simulator's ground-truth data.

**Predict:** The duck's maximum speed is 0.3 m/s, while the person walks at 0.45 m/s. Can the duck stay close over a 130 s run?

:::{dropdown} Answer
Mostly. The person pauses for 2 s at each corner of the loop, giving the duck time to catch up. On longer straight sections, though, the distance grows well past the band the scorer accepts.
:::

![A person in a purple vest walks across the playroom's colored mat while the small Microduck follows a short way behind. A caption at the lower left names the behavior, follow. An inset at the top right shows the duck's head camera, with a cyan box around the person's legs](videos/O1-follow-hero.mp4)

By the end of this lesson, you'll be able to:

- **Run** the duck behind a walking person, first using ground truth and then using the detector.
- **Explain** the four stages that turn camera images into walking commands.
- **Interpret** the controller's four states and the run's score.
- **Compare** detector-based following with ground-truth following.

## Follow the Person

Open the Sim and Isaac ROS terminals as you did for the ball game. Both need the same `ROS_DOMAIN_ID` and FastDDS profile, set with the `export` lines in [Open the Terminals](00-before-you-start.md#open-the-terminals).

Start with ground-truth perception. This lets you test the following controller without introducing errors from the detector.

1. In the Sim terminal, navigate to the Isaac Sim folder and start the simulation. The `--walker` option replaces the stationary person with a walking character:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/isaacsim
   ./python.sh ~/microduck/sil/sim_demo.py --scene ~/microduck/sil/sil-02-start.usda \
     --walker --seed 0 --seconds 130 --out ~/microduck/sil/runs/follow_gt_0
   ```

2. In the Isaac ROS terminal, navigate to the course folder and launch the nodes. The simulation waits for the runner before starting. Here, `follow_params` specifies the maximum person speed the controller accounts for and sets a slightly shorter target distance:

   ```{code-block} bash
   :class: copy-code run-code

   ros2 launch duck_demo duck_demo.launch.py behavior:=follow perception:=gt \
     follow_params:=bound_vmax:=0.6,target_dist:=0.75 \
     follow_out:=$PWD/runs/follow_gt_0/follow_gt_0.jsonl
   ```

3. Open a third terminal in the container to monitor the controller's state. It needs the same setup as the Isaac ROS terminal: the container lines from [Build the ROS 2 Workspace](00-before-you-start.md#build-the-ros-2-workspace) and the `export` lines in [Open the Terminals](00-before-you-start.md#open-the-terminals).

   ```{code-block} bash
   :class: copy-code run-code

   ros2 topic echo /follow/state --field data
   ```

**Check:** You should see the state alternate between `following` and `holding`. The simulation ends automatically after 130 s of simulated time.

## The Four Stages

The following system consists of four ROS nodes. Each node passes its output to the next. Hover over or tap each stage to see what it does.

````{only} html

```{raw} html
<figure>
  <iframe class="interactive-learning-diagram" src="../_static/interactive/following-a-person-stages.html" title="The four stages of following a person: See, Track, Decide and Walk, with the topic each publishes and the four states of the Decide controller; hover over or select a stage or state for details" loading="lazy" style="display:block; width:100%; height:396px; border:0;"></iframe>
  <figcaption>Four stages in a row: See, Track, Decide and Walk. Each publishes a topic that the next one reads. Isaac Sim sits below them and exchanges the camera image and the joint targets with the nodes.</figcaption>
</figure>
<p><a href="../_static/interactive/following-a-person-stages.html" target="_blank" rel="noopener">Open the diagram in a separate window.</a></p>
```

````

````{only} not html

```{figure} images/O1-follow-pipeline.png
:alt: Four boxes in a row. 1 See: the perception node turns the camera image into a person position on the floor and publishes it on /person_estimate. 2 Track: person_tracker smooths those positions into a moving track on /person_track. 3 Decide: follow_person works out a walking command that keeps the duck 0.8 m behind and publishes it on /cmd_vel. 4 Walk: policy_runner turns the command into joint targets on /joint_command. Below, Isaac Sim holds the playroom, a walking person and the duck with its head camera, and exchanges the camera image and the joint targets with the nodes

Topic names are shown with the node that publishes them. With `perception:=gt`, a `gt_perception` node publishes `/person_estimate` from the simulator's ground truth instead of from the camera.
```

````

## Score the Run

After the simulation finishes, `follow_check.py` reads the files in the run folder and evaluates the duck's performance against the simulator's ground-truth trace. That way, errors in the duck's own estimates cannot make the score look better than the actual result.

The scorer measures the distance between the duck and the person's feet. It excludes the first 10 s, when the duck is catching up from its initial distance of 1.4 m.

1. Confirm that the run folder contains `trace.json`, `result.json`, and `follow_gt_0.jsonl`.

2. Run:

   ```{code-block} bash
   :class: copy-code run-code

   python3 ~/microduck/sil/follow_check.py ~/microduck/sil/runs/follow_gt_0 --mode gt
   ```

**Check:** The output should end with `"pass": true` and an empty `fails` list. A good ground-truth run has high `in_band_pct`, re-acquires the person after every turn, and has `contact_s` of 0.

The pass criteria were set before testing. A successful run must have no falls, no contact (defined as a distance below 0.3 m), and successful re-acquisition after every turn. The duck must also stay between 0.5 and 1.2 m from the person for at least 85% of the scored time. For detector-based runs, that threshold is reduced to 70% to account for camera-estimation errors.

## Swap In the Detector

Now repeat the test using camera-based perception instead of ground truth. Give the run a new name so its results stay separate:

```{code-block} bash
:class: copy-code run-code

ros2 launch duck_demo duck_demo.launch.py behavior:=follow perception:=detector \
  follow_params:=bound_vmax:=0.6,target_dist:=0.75 \
  follow_out:=$PWD/runs/follow_det_1/follow_det_1.jsonl
```

In the Sim terminal, start the simulation with the new seed and output folder:

```bash
cd ~/isaacsim
./python.sh ~/microduck/sil/sim_demo.py --scene ~/microduck/sil/sil-02-start.usda \
  --walker --seed 1 --seconds 130 --out ~/microduck/sil/runs/follow_det_1
```

In a detector-based run, the simulation waits for each camera frame. When it finishes, run `follow_check.py` with `--mode detector`.

**Predict:** Detector estimates are noisier than ground truth. Which pass criteria are most likely to be affected?

:::{dropdown} Answer
The percentage of time spent in the distance band and the number of turns successfully re-acquired. The camera has a limited view, and the person may appear only as a pair of legs. After a turn, the person can disappear from the image for several seconds, leaving the duck without a position to follow.
:::

**Check:** Look for `follow_det_1.jsonl` and `follow_det_1_det.jsonl` in the run folder. The first records the controller's states; the second records each detector box and its estimated floor position.

Detector results vary more than ground-truth results, so your numbers may differ. If the detector loses sight of the person for extended periods, the run can fail. If your detector run fails, the logs can help explain why.

## Practice

### Challenge

Run seeds 0, 1, and 2 with `perception:=gt` and `follow_params:=bound_vmax:=0.6,target_dist:=0.9`. Compare the percentage of time in band against runs using the original target distance of 0.75 m. To pass the challenge, none of the runs should include a fall or contact with the person.

### Check Your Understanding

With the same seed and controller, a run scores 90% in band using ground truth but only 25% using the detector. Where would you investigate first?

:::{dropdown} Answer
Start with the detector's position estimates rather than the controller. `follow_det_1_det.jsonl` records each detection box, while the `searching` percentage in the score indicates how long the duck went without a usable track. Because the controller performs well with ground truth, perception is the more likely source of the problem. Look for periods when the detector fails to box the person, and check which direction the duck was facing at those times.
:::

## Key Takeaways

- Evaluate following behavior over the full run using simulator ground truth, not just the duck's own estimates.
- Test the controller with ground truth before introducing the detector. If the ground-truth run passes but the detector run fails, investigate perception first.
- Use a tracker between perception and control to prevent individual noisy detections from causing abrupt steering changes.

## Troubleshooting

:::{dropdown} Troubleshooting: following a person

- **The person doesn't appear, or the duck stays still.** Confirm that the launch command includes `behavior:=follow` and the simulation command includes `--walker`. The launch waits for the simulation.
- **The score reports `short run`.** The simulation ended before 120 s. Make sure the simulation command includes `--seconds 130` and that Isaac Sim was not stopped early.
- **The duck spends much of the detector run in `searching`.** Compare the `_det.jsonl` file with the state log. An empty `est` means the detector did not see the person. If boxes are present but the track is stale, the estimates were rejected.
- **`trace.json` is missing.** The scorer needs the files written when the simulation finishes. Let the run complete all 130 s.

:::

```{include} ../_snippets/get-help-discord.md
```
