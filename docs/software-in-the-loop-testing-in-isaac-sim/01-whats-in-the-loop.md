---
pager-prev: 00-before-you-start
pager-next: 02-connecting-the-duck-to-ros-2
---

# What's in the Loop

```{raw} html
:file: ../_includes/module-types/lecture.html
```

The duck's walking and ball-game software is ready. But before running it on the real robot, we need to test it.

**Predict:** What could go wrong if we tested the software on the real duck first?

:::{dropdown} Answer

The duck could lose its balance and fall. It would also be difficult to repeat the same test under identical conditions. For example, we couldn't reliably place the ball in exactly the same position ten times to check whether the duck behaves consistently.

:::

```{figure} images/01-sil-loop.svg
:alt: Diagram showing Isaac Sim running the playroom, duck, ball, and person. Isaac Sim publishes the clock, IMU, joint states, head-camera image, and TF through ROS 2 and receives joint commands. Outside Isaac Sim, three ROS 2 nodes run in Isaac ROS on the same computer. The perception node estimates ball and person positions, ball_game generates velocity commands and selects a policy, and policy_runner converts sensor data and commands into joint commands at 50 Hz. Separate test tools read simulator ground truth to evaluate each run but are not part of the robot software.
:width: 100%

The software-in-the-loop setup: Isaac Sim simulates the duck and its environment, ROS 2 nodes in Isaac ROS run the robot software, and separate test tools evaluate the results.
```

[Isaac ROS](https://nvidia-isaac-ros.github.io/) is a set of GPU-accelerated ROS 2 packages, plus a development container. We run the duck's software in that container. Its nodes talk to Isaac Sim over ROS 2 topics, just as they would with a real robot. We use it because it gives us a ready-made ROS 2 Jazzy environment on the same computer as Isaac Sim.

## Three Ways to Run the Ball Game

We can test the ball game in three different setups. The main difference is **where the robot software runs and how it communicates with the simulated duck.**

**All in Isaac Sim**

The ball-game software runs as scripts directly inside Isaac Sim. The scripts can access information from the simulator without using ROS 2 messages.

**Software in the Loop (SIL)**

The robot software runs as separate ROS 2 nodes on the same workstation as Isaac Sim. These nodes communicate with the simulated duck through ROS 2, just as they would communicate with a real robot.

We can also use temporary replacements for components that aren't ready yet. For example, until we introduce the detector in *Swapping In Perception*, the `perception` node uses ground-truth ball and person positions from Isaac Sim instead of detecting them from camera images.

**Hardware in the Loop (HIL)**

The robot software runs on a computer like the one a real robot would carry, such as an [NVIDIA Jetson](https://www.nvidia.com/en-us/autonomous-machines/embedded-systems/). Isaac Sim continues to simulate the duck and its environment.

The real duck runs on a small onboard computer with a Rockchip RK3566 processor, and its software has no ROS 2 interface. For our HIL setup, we use a Jetson instead. A Jetson is a compact computer designed for robotics and other edge AI applications.

## What Each Setup Can Reveal

Each setup helps us answer different questions.

With **SIL**, we can check whether the robot software works correctly and whether its components communicate as expected. For example, we can verify that joint names match, commands stay within valid ranges, and the duck lines up with the ball before kicking.

**HIL** adds another level of testing. By running the software on a robot-class computer, we can measure whether it runs fast enough and how much communication delay the network introduces.

In both SIL and HIL, the camera, sensors, environment, and physics remain simulated.

```{figure} images/01-three-setups.svg
:alt: Comparison of three testing setups. All in Isaac Sim runs robot software as scripts inside the simulator on a workstation, using function calls. Software in the loop runs separate ROS 2 nodes on the workstation, communicating through ROS 2. Hardware in the loop runs the same ROS 2 nodes on a Jetson, communicating with Isaac Sim over Ethernet. All three use simulated sensors, environments, and physics. Green cells identify the real software or hardware being tested.
:width: 100%

Comparing the three setups: where the robot software runs, how it communicates, and which components remain simulated.
```

## A Loop That Cheats

Imagine that `policy_runner` reads the duck's position and orientation directly from the Isaac Sim stage instead of receiving sensor data through ROS 2.

**Which testing setup does this represent, and what problems could it hide?**

:::{dropdown} Answer

This is an **all-in-Isaac-Sim approach**, not a proper SIL setup.

By reading the stage directly, the runner bypasses the ROS 2 sensor interface. As a result, problems with the IMU data or its ROS 2 communication path could go unnoticed.

This also creates a problem when moving to real hardware: the real duck cannot access simulator ground truth.

:::

## Practice

### Challenge

Draw a new version of the first diagram that shows the **HIL setup** instead of SIL.

Your diagram is correct when:

- The robot software runs on the Jetson instead of the workstation.
- Every connection between Isaac Sim and the Jetson uses a ROS 2 topic.
- No software running on the Jetson reads ground truth directly from Isaac Sim.
- The test tools remain on the workstation and can still access ground truth to evaluate the results.

### Check Your Understanding

Imagine you're developing navigation software for a robot vacuum.

Explain where the navigation software would run in each of the three setups: all in the simulator, SIL, and HIL.

**What would each setup help you test?**

:::{dropdown} {octicon}`dependabot` Agent Tutor Prompt

Copy this prompt and include your answer:

> Review my answer to this question: A robot vacuum has navigation software. Place that software in three setups, all in the simulator, software in the loop (SIL) and hardware in the loop (HIL), and say which question each setup answers.
>
> My answer: [paste your answer here].
>
> Check whether I said that all in the simulator runs the software as scripts inside the simulator, that SIL runs it as separate ROS 2 nodes that only see ROS 2 messages and so tests logic and interfaces, and that HIL runs it on the vacuum's own kind of computer and so tests speed and network delay. Ask for missing context rather than assuming it. Identify what I explained well, point out one gap or misconception, and ask a follow-up question that helps me improve my answer. Let me revise it before supplying a complete answer.

:::

## Key Takeaways

- **All in Isaac Sim:** The robot software runs inside the simulator and can access simulator data directly.
- **Software in the Loop (SIL):** The robot software runs as separate ROS 2 nodes and communicates through ROS 2 interfaces. Use SIL to test software logic and communication, such as whether the duck correctly lines up with the ball before kicking.
- **Hardware in the Loop (HIL):** The software runs on a robot-class computer while the environment remains simulated. Use HIL to test performance and communication delays, such as whether `policy_runner` can maintain its 50 Hz update rate on a Jetson.

The key distinction is that **robot software in SIL and HIL should not read simulator ground truth directly.** Ground truth is reserved for test tools or explicitly defined temporary stand-ins.
