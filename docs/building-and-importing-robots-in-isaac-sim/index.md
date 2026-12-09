# Building and Importing Robots in Isaac Sim

![Four side views of the duck on its stand: standing with legs slightly bent; sitting, with its hips and knees folded so the legs come up in front of the body; looking up, with the head tipped back; and looking down at the floor ahead.](images/05-four-poses.jpg)

This module has two parts. First, we get familiar with Isaac Sim. Then, we import and test our first robot.

In the first part, we get our bearings:

- [Getting Around Isaac Sim](01-getting-around-isaac-sim.md): We started with a small exercise to get familiar with the user interface.

In the second part, we imported our first robot into Isaac Sim:

- [Choose Your Path](04-choose-your-path.md): compare the two ways to import it.
  - [URDF Import](04a-urdf-import.md): import the duck's URDF, finish its drives and test it.
  - [Agentic Import](04b-agentic-import.md): direct an AI agent to import Pollen's MJCF, then validate and test the result.
- [Poses on a Stand](05-poses-on-a-stand.md): hold the duck on a stand and switch poses from the keyboard.
- [Camera and IMUs](06-camera-and-imus.md): mount the head camera and two IMUs, and check what they report with a ball and a person in front of the duck.
- [Conclusion](07-conclusion.md): build the stand, ball, person and sensors again from your own duck as a challenge.

```{learning-objectives}
- Identify the parts of the Isaac Sim window, and add a rigid body and a collider so a cube falls and rests on the ground.
- Describe what a URDF or MJCF file holds, and what an import still needs from us, such as joint drives and colliders.
- Import the Microduck by URDF or with an AI agent, then set its colliders and joint drives.
- Test the imported duck by checking its file and running Snap to Limits to move each joint to its limits.
- Use a stand to hold the duck in poses, then add a head camera and two IMUs and read what they report.
```

:::{toctree}
:maxdepth: 2
:hidden:

Overview <self>
00-before-you-start
01-getting-around-isaac-sim
04-choose-your-path
04a-urdf-import
04b-agentic-import
05-poses-on-a-stand
06-camera-and-imus
07-conclusion
:::
