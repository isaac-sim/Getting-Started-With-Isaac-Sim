---
pager-prev: 08-swapping-in-perception
pager-next: O1-optional-following-a-person
---

# Conclusion

The duck's software ran outside Isaac Sim and reached it only over ROS 2.

![The playroom mat seen from low down, with a blue ball, a brown toy ball in the foreground and a standing person's legs at the right. The small colored Microduck walks in from the left toward the blue ball, and the blue ball ends up at the person's feet. An inset in the top right shows the duck's head camera, with an orange box on the ball and a cyan box on the person](videos/00-ball-game-hero.mp4)

## What the Results Showed

On ground truth, the game delivered the ball without trouble. On the detector, it delivered fewer games and took much longer, with the rest timing out. The game logic and the walking policy were the same in both, so the detector is the first place to look. The detector failures were wrong ball ranges and a toy ball mistaken for the game ball. Ground truth let us trace each one to the estimate that caused it, which a real duck can't do.

## Challenges

You now have a duck that walks, sees, plays a game, and reports its score. Now make it yours. Pick one challenge below, or invent your own. Everything you need is already in this module.

When you finish, record a short clip and write two sentences about what the test showed. We'd love to see what you build.

### Challenge 1: Invent a New Game

The ball game is one behavior node. It switches between a walk policy and a kick policy, and Isaac Sim's ground-truth data scores each run.

What else could the duck play? Maybe it herds the ball into a zone, dribbles it around a cone, or plays fetch with the person. Or it could be a game nobody has thought of yet.

Start by writing what winning means. Then build the game and run it with 10 seeds, scoring each run from ground truth.

**You're done when:**
- Your game runs from start to finish with 10 seeds.
- You can say what success means in one sentence.
- The score comes from ground-truth data, so you don't have to rely on the video.
- Your duck software talks to Isaac Sim only through ROS 2, just like in the course.

:::{dropdown} {octicon}`dependabot` Agent Guide Prompt

Copy this prompt and fill in the brackets:

> I'm designing my own game for the Microduck, building on the ball game from lesson 07. My game: [describe it in a sentence or two].
>
> Act as a coach, not a code generator. First ask me to state, in my own words, what counts as success and which ground-truth values I'd use to score it. Then help me sketch the states of the behavior node (for example: search, approach, act, done) and which policy runs in each. Ask me what each state subscribes to and publishes before you suggest anything.
>
> Keep these rules: the game node runs outside Isaac Sim and reads only ROS 2 topics, with sim time. Scoring may read ground truth, but the game logic may not unless I am deliberately testing the ground-truth setup. If my design breaks either rule, tell me which one and ask how I'd fix it.
>
> Give hints and questions before code. Write code only for the part I'm stuck on, and ask me to predict what it will do before I run it. When I have ten seeded runs, help me check that my success definition matches what the numbers say, and ask whether my score could pass while the clip looks wrong.

:::

### Challenge 2: Give the Duck a Personality

In lesson 02, you sent one joint command and the duck turned its head. That's a small movement, but it can say a lot.

Try giving the duck feelings. It could tilt its head when it spots the ball, look around when it loses the ball, or celebrate when it delivers the ball. Choose moments that matter to your duck.

**You're done when:**
- The duck shows at least 2 different expressions.
- Your node starts each one by itself from a ROS 2 topic or a game state, not by hand.
- The duck can still walk and kick while its head moves.
- With 10 seeds, the game scores within 1 seed of what it scored before. The duck can be expressive without playing worse.

:::{dropdown} {octicon}`dependabot` Agent Guide Prompt

Copy this prompt and fill in the brackets:

> I want to give the Microduck expressive head or body movements by publishing joint commands by name on `/joint_command`, as in lesson 02. My idea: [describe the expressions and when they should happen].
>
> Coach me; don't write the whole node. Start by asking which topic or state will trigger each expression, and how my node would know it (from `/joint_states`, `/imu`, the camera, or the game's state). Ask which joints I'd move and what range is safe. Have me check the joint names with `ros2 topic echo /joint_states --once --field name` before I use them.
>
> Raise this question with me: the walking policy is also commanding joints. Which joints does it own, and which are free for me? Ask me how I'd avoid fighting it, and what I'd see in the sim if I did.
>
> Then ask me to predict whether my expressions change the game's score, and help me test that with the same ten seeds. If the score moves, help me find out why before suggesting a fix.

:::

### Challenge 3: Break the Duck (Gently)

Good engineers find out how things fail before the real world does. Here you get to be the one who causes the trouble.

The duck software relies on a few topics: the camera, IMU, joint states, joint commands, and `/clock`. Pick one. Put a relay node between the duck and the software. Have the relay delay, drop, freeze, or change the messages. Then make the fault a little bigger each time, until the game result changes.

Once you find that point, decide what the software should do. Should it keep going through the fault? Or should it stop and show an error?

**You're done when:**
- You've found one fault and measured its size. For example: "If the relay drops more than 30% of the camera frames, the score drops well below the clean run."
- You measured it with the same 10 seeds as the clean run, so the comparison is fair.
- You wrote one sentence that says if the software should keep going or stop, and why. There's no wrong answer, but there should be a reason.

:::{dropdown} {octicon}`dependabot` Agent Guide Prompt

Copy this prompt and fill in the brackets:

> I'm testing how the Microduck's software handles faults at the ROS 2 boundary, using the ten-seed ball game from lesson 07 as the baseline. I want to inject this fault: [topic and fault type, for example "delay `/duck/head_camera/image_raw` by 200 ms"].
>
> Coach me through this as an experiment. First ask me to predict what will happen to the game and why, and which part of the pipeline will notice first. Then help me design a relay node that sits between the duck and the game: remap the topic so the game reads the faulty one, and keep the original topic untouched. Ask me how I'll make the fault size adjustable so I can sweep it.
>
> Hold me to these points: the baseline and every fault run use the same ten seeds; I change one thing at a time; the relay uses sim time, not wall time, and ask me why that matters; I record the smallest fault that changes the score, not just that something broke.
>
> When I have results, ask me whether the failure was graceful (the duck stopped, searched or recovered) or silent (it kept going with bad data), and help me argue whether the software should tolerate this fault or fail loudly. Give hints and questions before code.

:::

## Where to Go Next

[Generating Synthetic Data for Perception in Isaac Sim](../generating-synthetic-data-for-perception-in-isaac-sim/index.md) shows how to train a detector that tells the game ball from a toy.

[Getting Started with Isaac Lab](https://isaac-sim.github.io/IsaacLab/main/source/setup/quickstart.html) covers training your own walking or kicking policy, which you can then plug into `policy_runner`.

## Credits

The playroom uses assets from [SimReady Central](https://huggingface.co/spaces/nvidia/simready-central), available under the [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/) license. The asset list is in the credits of [Authoring Simulation-Ready Assets in Isaac Sim](../authoring-simulation-ready-assets-in-isaac-sim/05-conclusion.md).

The Microduck is by [Pollen Robotics](https://huggingface.co/pollen-robotics/microduck-policies), with the robot's design in [`microduck_rl`](https://github.com/pollen-robotics/microduck_rl). Its walking and kick policies were trained in [Getting Started with Isaac Lab](https://isaac-sim.github.io/IsaacLab/main/source/setup/quickstart.html).

```{include} ../_snippets/get-help-discord.md
```
