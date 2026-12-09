# Getting Started With Isaac Sim

![The colored Microduck stands at the edge of the playroom's foam mat. It finds the blue ball with its head camera, walks to it, lines up and kicks it toward the standing person; the ball rolls across the mat and stops at the person's feet. An inset in the top right shows the head camera, with an orange box on the ball and a cyan box on the person.](videos/00-ball-game-hero.mp4)

**Learn how to build in Isaac Sim using Microduck.**

## What You Will Build

In this hands-on learning path, you'll learn the fundamentals of simulating robots in NVIDIA Isaac Sim through hands on exercises.

Along the way, you'll work through the key Isaac Sim workflows: **importing** **a** **robot,** **authoring** **simulation-ready** **assets,** **testing** **robot** **software** **over** **ROS** **2,** **and** **generating** **synthetic** **data**. Each module also provides ideas and resources for you to explore deeper on your own.

::::{grid} 1 2 2 2
:gutter: 2

:::{grid-item}
![Close-up of the cream and orange Microduck in a three-quarter view on a plain gray background: the round head with its yellow camera ring, the servo-bracketed legs and the orange feet](images/00-microduck-closeup.jpg)

**Microduck (Pollen Robotics):** the robot you import and check, joint by joint.
:::

:::{grid-item}
![The finished playroom from a high corner: the foam mat with the ball and the duck, the standing person, a shelf, a play table, a window and two posters, toys on the floor](images/00-playroom-overview.jpg)

**Environment Authoring:** the simulation-ready room you assemble around it.
:::

:::{grid-item}
![Four head-camera frames from the playroom floor, each with labeled boxes on the person's legs and on one or two balls](images/00-head-camera-boxes.jpg)

**Perception:** labeled head-camera frames for training a detector.
:::

:::{grid-item}
![The Microduck walking across the play mat in Isaac Sim, with two terminal windows laid over the scene showing real ROS 2 output: ros2 topic list filtered to the clock, imu and joint topics, and ros2 topic hz /imu reporting an average rate of 13.2](images/00-ros2-terminals-sim.jpg)

**Robot Software:** ran and tested over ROS 2.
:::
::::

## Choose Your Starting Point

[Isaac Sim](https://developer.nvidia.com/isaac/sim) is NVIDIA's reference framework for robotics simulation, testing, and synthetic data generation in physically based virtual environments.

In this learning path, you will:

```{learning-objectives}
1. Describe the key elements of a robot simulation and explain why each one matters.
2. Import a robot into Isaac Sim and verify that its joints, drives and sensors match the real robot.
3. Create simulation-ready assets and assemble them into a validated scene.
4. Evaluate robot software against the simulation over ROS 2 with repeatable, measured tests.
5. Generate synthetic data and use it to compare perception models.
```

The modules build one project in order, with milestones to start fresh or jump in at any module. If you're new to robot simulation, start at the top. If you've used Isaac Sim before, you can jump to **Building and Importing Robots** and follow links back as needed.

```{raw} html
<nav class="learning-path-diagram" aria-label="Choose your starting point">
  <div class="learning-path-root" aria-hidden="true">Choose Your<br>Starting Point</div>
  <ul class="learning-path-branches">
    <li><a href="robot-simulation-fundamentals/index.html">If you want the ideas behind robot simulation first, start with <strong>Robot Simulation Fundamentals</strong>.</a></li>
    <li><a class="learning-path-recommended" href="building-and-importing-robots-in-isaac-sim/index.html">If you're ready to open Isaac Sim, start with <strong>Building and Importing Robots</strong> and bring the duck in yourself.</a></li>
    <li><a href="authoring-simulation-ready-assets-in-isaac-sim/index.html">To build the playroom, the ball and the duck's camera, go to <strong>Authoring Simulation-Ready Assets</strong>.</a></li>
    <li><a href="software-in-the-loop-testing-in-isaac-sim/index.html">To run the duck's software over ROS 2 and play the ball game, go to <strong>Software-in-the-Loop Testing</strong>.</a></li>
    <li><a href="generating-synthetic-data-for-perception-in-isaac-sim/index.html">To teach the duck to see the ball and the person, go to <strong>Generating Synthetic Data for Perception</strong>.</a></li>
  </ul>
</nav>
```

## Get the Course Files

All scripts, scenes, and detectors used in the lessons are in the `course-files` folder of the course repository.

1. Install Git and Git LFS. The repository stores its scenes, images and detector files with Git LFS, so a zip download wouldn't hold the real files.

   ```{code-block} bash
   :class: copy-code run-code

   sudo apt install -y git git-lfs
   git lfs install
   ```

2. Clone the repository, then copy its `course-files` folder to `~/microduck`:

   ```{code-block} bash
   :class: copy-code run-code

   git clone https://github.com/isaac-sim/Getting-Started-With-Isaac-Sim.git
   cp -rT Getting-Started-With-Isaac-Sim/course-files ~/microduck
   ```

   The `-T` makes the copy land in `~/microduck` itself, whether or not that folder exists yet, so you can run it again after a `git pull`.

Each module has its own folder, named after the folder you work in:

| Folder | Module |
|---|---|
| `robot-import/` | Building and Importing Robots |
| `authoring/` | Authoring Simulation-Ready Assets |
| `sil/` and `ros2_ws/` | Software-in-the-Loop Testing |
| `synthetic-data/` and `ros2_ws/` | Generating Synthetic Data |

The `course-files/README.md` file lists what's in each one. The lessons that need the ROS 2 workspace show how to build it.

```{include} ./_snippets/agent-tutor.md
```

:::{toctree}
:maxdepth: 3
:hidden:
:caption: Modules

robot-simulation-fundamentals/index
building-and-importing-robots-in-isaac-sim/index
authoring-simulation-ready-assets-in-isaac-sim/index
software-in-the-loop-testing-in-isaac-sim/index
generating-synthetic-data-for-perception-in-isaac-sim/index
:::

:::{toctree}
:maxdepth: 3
:hidden:
:caption: Recommended Resources

Explore more NVIDIA Robotics Learning content<https://www.nvidia.com/en-us/learn/learning-path/robotics/>
:::
