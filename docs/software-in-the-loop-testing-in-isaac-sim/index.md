# Software-in-the-Loop Testing in Isaac Sim

![The playroom mat seen from low down, with a blue ball, a brown toy ball in the foreground and a standing person's legs at the right. The small colored Microduck walks in from the left, lines up with the blue ball and kicks it toward the person, then stands still. A panel at the right shows the ROS nodes and topics that carry the simulator's ground truth to the policy runner, and the ball game's state machine lighting up settle, approach, align, line_up, kick and wait in step with the video.](videos/00-ball-game-hero.mp4)


Software-in-the-loop (SIL) testing runs a robot's actual control and autonomy code against a simulated environment and simulated sensors and actuators, with no physical hardware involved.
This is useful for several reasons:
- Bugs in perception, planning, and control logic can be caught early, before they risk damaging expensive hardware or endangering people.
- Tests can be run faster than real time, in parallel, and at scale, covering thousands of scenarios, including rare or dangerous edge cases (sensor failures, extreme weather, unusual obstacles) that would be impractical or unsafe to recreate in the real world.
- Tests in simulation are repeatable and deterministic, so a failure can be reproduced exactly, debugged, and verified as fixed, and it fits naturally into continuous integration pipelines so every code change is automatically regression-tested.

SIL testing enables faster development cycles, lower costs, and greater confidence in the software before it ever touches a real robot.

```{learning-objectives}
- Differentiate all-in-simulator, software-in-the-loop and hardware-in-the-loop setups by what each can reveal about the duck's software.
- Connect Isaac Sim to ROS 2 so that the duck publishes its sensors and accepts joint commands by name.
- Run a learned walking policy in ROS 2 nodes outside Isaac Sim.
- Test the ball game end to end over ten seeded ball placements, scoring each run from ground truth.
- Evaluate the walking policy on slick floors and the detector against ground truth, using the same seeds.
```

:::{toctree}
:maxdepth: 2
:hidden:

Overview <self>
00-before-you-start
01-whats-in-the-loop
02-connecting-the-duck-to-ros-2
03-walking-with-a-learned-policy
06-testing-the-policy-itself
07-the-ball-game-as-a-sil-test
08-swapping-in-perception
10-conclusion
O1-optional-following-a-person
:::
