# Isaac Sim in the Picture

```{raw} html
:file: ../_includes/module-types/lecture.html
```

```{image} images/05-isaac-sim-icon.png
:alt: The Isaac Sim icon: a robot arm with a gripper standing on a green grid floor.
:width: 180px
:align: center
```

Isaac Sim is an open-source, fully extensible reference application enabling developers to train, simulate, and validate AI-based robots in physically-based virtual environments. This lesson connects the simulator concepts to the tools you'll find in Isaac Sim. We'll also look at three common workflows and where you'll begin using them.


## Workflows

A robot simulator combines a scene description, physics engine, renderer and sensor models, execution system, and software interfaces. These parts work together when we test robot software.

We'll use three Isaac Sim workflows:

- **Authoring:** Build a simulated robot and its environment.
- **Software in the loop (SIL):** Run the software intended for the real robot against a simulated robot, then evaluate its behavior using ground truth.
- **Synthetic data generation (SDG):** Generate labeled sensor data from the scene to train perception models.

```{figure} images/05-three-workflows.jpg
:alt: Three images side by side, left to right. Authoring: the finished playroom from a high corner with the Microduck, the ball and a woman on the play mat. Synthetic data generation: four head-camera frames with labeled boxes around the ball, small toys and the person's legs. Software in the loop: a frame from the ball game, the duck's view near the person's feet with the ball, and an inset overview of the mat.
:width: 100%

The three workflows you'll use in later modules. Authoring builds the scene that SDG and SIL both use. Left: the Microduck's playroom, built in Isaac Sim. Middle: labeled images from its head camera. Right: the duck's software playing a ball game in the simulated playroom.
```

### Authoring

We import the robot description from a URDF (Unified Robot Description Format) file, which defines the robot's links and joints. Isaac Sim can also import CAD models.

Next, we add the environment and the objects the robot will interact with. Isaac Sim stores the scene using OpenUSD, a framework for describing 3D scenes.

The URDF importer creates collision shapes and joint drives. We must still check that they work as intended. A wheel's collision shape should touch the floor where the real wheel does. An object the robot pushes needs a collision shape too. Without one, the robot passes straight through it.

Joint drives should respond to commands like the real motors. Each camera also needs the correct position and orientation relative to the link it's mounted on. Errors in the scene can affect every SIL test and SDG run that uses it.

### Software in the Loop

In SIL testing, we run the same robot software we intend to deploy on hardware, but connect it to Isaac Sim instead. That includes a simple drive-or-stop rule. Testing the actual program matters: a substitute might behave differently from the software we'll eventually deploy.

Isaac Sim connects to robot software through its bridge to ROS 2, the robot middleware. The bridge publishes simulated camera images and IMU readings as ROS 2 messages, and sends commands from the software back to the simulated robot.

We can also test learned control policies this way. A policy may be trained in a separate learning framework, then run against the simulated robot. It reads joint angles and IMU data from Isaac Sim and sends updated joint targets many times per second.

For a fair comparison between runs, we need the same starting conditions. Resetting the simulated robot isn't always enough. We also need to reset the separate software program's state and account for messages still in transit.

We evaluate each run by comparing the robot's behavior with ground truth. Timing matters too. A late detection causes a late reaction. Before we change the control logic, we check how often the camera produces images and how long the messages take to reach the software.

### Synthetic Data Generation

A camera-based object detector needs labeled training images, often thousands of them. Capturing real images and marking every object by hand takes considerable time.

Isaac Sim can generate labeled images from the scene we've built. We choose what to vary, such as lighting or object placement. For each variation, Isaac Sim renders the view from the robot's camera and produces labels such as bounding boxes and segmentation masks.

The labels come from simulator ground truth, so they accurately describe the simulated scene, provided the objects have the correct class names, such as "box" or "person." We can also generate more variations than would be practical to arrange in a real space.

But accurate labels don't guarantee a useful detector. If the simulated materials or lighting differ from reality, a detector trained on those images may struggle with real camera data. That's why we still need to evaluate it on real images.

## Where Everything Lives

Each simulator component has a counterpart in Isaac Sim.

````{only} html

```{raw} html
<figure>
  <iframe class="interactive-learning-diagram" src="../_static/interactive/simulator-components.html?mode=isaac" title="Where each simulator component lives in Isaac Sim: select a component to see its Isaac Sim name and details" loading="lazy" style="display:block; width:100%; height:351px; border:0;"></iframe>
  <figcaption>We can map every simulator component to a part of Isaac Sim.</figcaption>
  <div class="visually-hidden">
    <p>Text version. Robot software sits outside Isaac Sim and connects to its software interfaces. The other six components sit inside Isaac Sim, as follows.</p>
    <ul>
      <li><strong>Scene description:</strong> an <strong>OpenUSD stage</strong>: the scene currently open in Isaac Sim. It contains a hierarchy of <strong>prims</strong> representing objects and parts, such as robot links and furniture. Robot and environment assets can be included by reference, linking to their files instead of copying them.</li>
      <li><strong>Physics engine:</strong> <strong>PhysX</strong> is the default; <strong>Newton</strong> is also available as an experimental backend. The engine simulates rigid bodies, collision shapes (colliders), articulated robots (articulations), and joint drives.</li>
      <li><strong>Renderer:</strong> the <strong>RTX renderer</strong> uses ray tracing to produce images by simulating how light travels through the scene.</li>
      <li><strong>Sensor models:</strong> cameras, RTX lidar (a laser range sensor), and RTX radar use rendering to generate readings. Physics-based sensors include the <strong>IMU</strong> (inertial measurement unit), which measures acceleration and rotation.</li>
      <li><strong>Execution system:</strong> the <strong>simulation loop</strong>, controlled through Play, Pause, and Stop in the app or corresponding Python functions. Stop ends a run; the next Play begins a new one.</li>
      <li><strong>Software interfaces:</strong> <strong>Python scripting</strong>, <strong>OmniGraph</strong> (a visual tool for connecting nodes into graphs that run with the simulation), the <strong>ROS 2 bridge</strong>, and other interfaces.</li>
    </ul>
  </div>
</figure>
```

````

Ground truth isn't a separate component in this diagram. Isaac Sim makes it available alongside sensor data, including object poses and segmentation labels. This lets us compare a sensor's observations with what was actually present in the simulated scene.

## What You'll Use First

In the hands-on lessons, you'll put these fundamentals to work in Isaac Sim:

| Fundamentals idea | What you'll do with it |
| --- | --- |
| Hierarchy, frames, and poses | Inspect a robot's structure, mount a camera on the right link, and read a link's pose in the world. |
| Collision vs. visual geometry, joints, articulation | Find out why a joint doesn't move, or why a ball rests above the floor. |
| Command types and actuator models | Send position targets to a joint, and tune its stiffness and damping to see how it settles. |
| Time steps and update rates | Keep the walking policy in step with simulation time, not the wall clock. |
| Reset and repeatable starts | Repeat a test from the same seeded starting positions. |
| Observation, ground truth, and latency | Compare the detector's estimates with ground truth, and remove the policy's one-step velocity delay to see what changes. |
| Scale and labels | Generate varied, labeled images to train perception models. |

### Practice

#### Check Your Understanding

For each symptom, choose the component from the **Where Everything Lives** diagram you'd inspect first. What would you check?

- (a) Object detections reach the robot's software late.
- (b) The robot's camera image doesn't show a box that's directly in front of the robot in the scene.
- (c) After a reset, the robot arm is already swinging toward its target.

:::{dropdown} Answer

- **(a) Software interfaces or sensor models:** Check the camera's image rate and the delay in sending messages through the ROS 2 bridge. The execution system's update schedule is another reasonable place to start.
- **(b) Sensor models:** Check the camera's position, orientation, and field of view. It might be pointing over the box. Then inspect the scene description to confirm the box is where you expect and is visible to the camera.
- **(c) Execution system:** Check what the reset restores. The robot's pose may have been reset without clearing its joint velocities, or the controller may still be sending commands from the previous run.

:::

#### Apply What You Learned

A robot passes straight through an obstacle that's visible in the Viewport. Which two simulator components would you inspect, and what would you check in each?

:::{dropdown} {octicon}`dependabot` Agent Tutor Prompt

Copy this prompt and include your answer:

> Review my answer to this question: In Isaac Sim, a robot moves straight through an obstacle I can see in the viewport. Its software is supposed to stop it when a camera detector sees an obstacle nearby. Name two simulator components I'd check (from scene description, physics engine, renderer, sensor models, execution system, software interfaces) and what I'd look for in each.
>
> My answer: [paste your answer here].
>
> Check whether I distinguished two problems: **the robot passed through the obstacle** (check collision shapes in the scene description and physics engine: does the obstacle have a collider, and is it set to interact with the robot?) and **the robot didn't stop** (check sensor models and software interfaces: did the camera see the obstacle, and did the detection reach the software in time?). Accept any two components if I name a specific property to inspect. Ask for missing context rather than making assumptions. Tell me what I explained well, identify one gap or misconception, and ask a follow-up question to help me improve my answer. Let me revise it before giving a complete answer.

:::

:::{dropdown} Possible Approach

Several answers are possible. For example:

- **Scene description and physics engine:** Check whether the obstacle has a collision shape and is configured to collide with the robot. Without a working collider, the robot can pass through it even if the software is behaving correctly.
- **Sensor models and software interfaces:** Check whether the obstacle appears in the robot's camera image, not just in the Viewport. Then check whether detections reach the software, how often they arrive, and how much they're delayed.

The first explains why the robot **passed through** the obstacle. The second helps explain why it **didn't stop**.

:::

## Key Takeaways

- The simulator concepts you've learned have concrete counterparts in Isaac Sim, including the OpenUSD stage for scene description and PhysX for physics.
- SIL and SDG use the scene you author. A mistake in that scene can affect both testing and training data.
- When something goes wrong, identify the responsible simulator component before trying to fix it.

## Review

- A simulator combines a scene description with an update schedule. Its results depend on what the scene description represents and when each component updates.
- Robot software can only use the measurements provided through its interface. Delayed or noisy measurements can look like controller failures, so check timing and sensor data before changing the controller.
- Simulation enables inexpensive, repeatable tests at scale and provides privileged ground truth. These benefits depend on whether the setup is accurate enough for the test. Validate important results on physical hardware.
- Isaac Sim provides components for the simulator concepts covered here. Common workflows include building scenes, generating labeled data, and testing robot software in simulation.

## Conclusion

**Follow-up resources:**

- [What Is Isaac Sim?](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/index.html) explains how importing, configuring, simulating, and connecting fit together in Isaac Sim.
- [Physics Simulation Fundamentals](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/physics/simulation_fundamentals.html) covers time steps, rigid bodies, colliders, friction, and joints.
- [OpenUSD Fundamentals](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/omniverse_usd/open_usd.html) introduces the scene format used by Isaac Sim, including its default units.

Inspect the scene description, trace how the system behaves over time, and check how the robot's software connects to the simulated world.

```{include} ../_snippets/get-help-discord.md
```
