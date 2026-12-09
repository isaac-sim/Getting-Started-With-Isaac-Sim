# Connecting Robot Software

```{raw} html
:file: ../_includes/module-types/lecture.html
```

A robot is programmed to stop when an obstacle gets too close. During a test, though, it bumps into the obstacle. The log shows that the obstacle was still beyond the stopping threshold when the software last checked. The software followed its rule. So why did the robot collide?

**Predict:** The distance reading was 0.2 seconds old, and the robot was moving at about 0.2 meters per second. How much closer could the obstacle have been than the reading suggested?

:::{dropdown} Answer

About 4 cm closer, just from the robot's movement: 0.2 m/s × 0.2 s = 0.04 m. The robot kept moving after the measurement was taken. If the obstacle was moving toward the robot too, the actual gap could be even smaller.

:::

## Talking to the Simulator

The simulator moves the robot through its virtual environment and generates sensor measurements. The robot software reads those measurements and sends commands back. To connect the two, we need to understand what they exchange, and what can go wrong.

The diagram below shows that exchange as a loop, with each part linked to the section that explains it. Select a part to explore it.

````{only} html

```{raw} html
<figure>
  <iframe class="interactive-learning-diagram" src="../_static/interactive/robot-software-loop.html" title="How robot software connects to a simulator: select a part of the loop to explore it" loading="lazy" style="display:block; width:100%; height:370px; border:0;"></iframe>
</figure>
```

````

### Command Levels

A **command** requests an action, but its meaning depends on which part of the robot receives it. Driving forward at 0.2 meters per second is a body-motion command. Moving an elbow to 0.3 radians is a joint-position command. A torque command requests effort at a joint.

These commands are related through the robot's geometry, controllers, and physical response, but they aren't interchangeable. Sending `0.2` to the wrong interface could produce a completely different action.

A **controller** calculates commands to produce a desired behavior. A mobile robot may use several levels of control:

1. A **behavior** decides whether to drive or stop and requests a body velocity.
2. A drive controller converts that velocity into target speeds for the wheels.
3. Each motor applies torque to reach its target speed.

The number changes meaning at each level. A behavior's `0.2` might mean 0.2 m/s of forward motion, while a wheel-speed command of `0.2` means 0.2 radians per second. Robot arms use a similar hierarchy, with a planner issuing goals that controllers translate into joint commands.

When robot software requests "drive forward at 0.2 m/s," how does that command become motion in the simulator?

There are two ways to handle it:

- **Let the simulator handle the motion.** We send a target speed to a joint drive, and the simulator calculates the torque needed to reach it. This uses an idealized controller, which is often enough when we're testing higher-level robot behavior.
- **Run our own controller.** Our robot software uses a control algorithm, such as a PID controller, to calculate the required torque. The simulator applies that torque and computes how the robot moves. This is useful in software-in-the-loop (SIL) testing, where we want to test the controller itself.

There's also kinematic motion, where we set an object's position or velocity directly. This bypasses the forces and torques that would normally produce the motion, making it useful for moving props or cameras rather than testing robot dynamics.

The choice we make ultimately comes down to what we're testing. If we just need something to move at a given speed, the simulator can handle the control. If we want to test how the robot achieves that speed, we run the robot controller ourselves.

### Observations and Ground Truth

An **observation** is information the robot software can use. A camera, for example, provides an image of what's in its field of view. It can't show an object that's outside the frame or hidden behind something else.

A **sensor model** simulates what a sensor would measure. It can account for limitations such as range, noise, and delay. A camera model renders the scene from the camera's viewpoint. A range sensor model can cast rays and report where they hit.

Motors often use **encoders** to measure joint rotation. An absolute encoder reports the joint's position directly. A relative encoder reports how far the joint has turned since it started. Robots may also use **IMUs** (inertial measurement units) to measure body rotation and the direction of gravity. In simulation, these sensor models can derive their readings from the physics state.

The simulator knows more than the robot's sensors report. It knows the robot's world position and the exact position of each object. These values are **ground truth**: exact within the simulated world, even if that world differs from reality. The simulator can also generate image labels, such as which pixels belong to an object. For real images, we must annotate them by hand.

```{figure} images/03-headcam-ground-truth.png
:alt: Two copies of one frame from the duck's head camera, looking along the mats: a light-blue ball close in front and a person's legs farther back. The right copy adds a cyan box around the ball, a yellow box around the legs, and a panel reading Ground truth (world, m): ball x 0.50 y -0.00 z 0.06, person x 1.80 y 0.00, duck x 0.00 y 0.00.
:width: 100%

One frame from the Microduck's head camera in its playroom. Left: the camera image. Right: the same image with simulator-generated boxes for the ball and person, plus their ground-truth world positions.
```

Think of ground truth as an answer key. The robot normally has to estimate an object's distance from its camera image. We can compare that estimate with the simulator's known distance to measure accuracy. We can also feed ground truth directly to the software when we want to test another component without involving perception.

### The Feedback Loop

Consider a mobile robot approaching an obstacle. For now, assume an ideal sensor that measures the distance straight ahead. The obstacle stays visible, every reading is valid, and there is no noise or communication delay. Each reading therefore gives the gap between the robot's front and the obstacle.

We'll use this simple drive-or-stop rule to demonstrate the feedback loop. It isn't a complete safety controller. The stopping threshold is 0.5 meters, and the requested forward speed is 0.2 meters per second:

```{code-block} text
:class: view-code

If the latest valid distance to the obstacle is greater than 0.5 meters:
    request a forward speed of 0.2 meters per second
Otherwise:
    request a forward speed of zero
```

When the sensor reads 0.7 meters, the behavior requests forward motion. The drive controller converts that request into wheel speeds, and the motors turn the wheels. The simulator advances the robot, so the next sensor reading shows a smaller gap. When the reading reaches 0.5 meters or less, the behavior requests zero speed.

This cycle is a **feedback loop**: observations determine commands, commands change the robot's motion, and that motion changes the next observations.

![Diagram of the loop. Stop rule (distance greater than 0.5 m: 0.2 m/s, otherwise 0 m/s) sends a speed to the drive controller, which sends wheel speeds to the motors, which turn the wheels. Physics advances the robot and the gap to the obstacle shrinks, which changes the next reading from the sensor, which goes back to the stop rule. A dashed green arrow from physics to the drive controller marks the inner loop every 20 ms, reading the wheel encoders.](images/03-feedback-loop.svg)

The robot may not stop at exactly 0.5 meters. It can cross the threshold between readings, and it may continue rolling briefly while the motors brake.

The drive controller also runs a faster feedback loop. Every 20 milliseconds, it reads the wheel encoders and adjusts motor torque to maintain the requested wheel speeds, even if the load or slope changes.

An **open-loop** test works differently: it sends a fixed command sequence without using observations. For example, we could tell the robot to drive for three seconds and then stop. This lets us check its motion before adding sensing.

### Timing and Measurements

Now suppose the robot receives a distance reading of 0.6 meters, but the measurement was taken 0.2 seconds earlier. If the robot has continued straight toward a stationary obstacle at 0.2 meters per second, it has traveled another 0.04 meters. The current gap is therefore 0.56 meters, not 0.6 meters.

![Timeline from 0.0 s to 0.2 s. At 0.0 s the sensor measures a gap of 0.60 m and timestamps it. At 0.2 s the stop rule reads 0.60 m, but the true gap is 0.56 m. The shaded span between them is the 0.2 s latency, during which the robot keeps moving: 0.2 m/s times 0.2 s is 0.04 m.](images/03-latency-timeline.svg)

This is the effect of **latency**: the delay between an event and when its information becomes available for use. The 0.6-meter reading was correct when measured. But by the time the stop rule uses it, the robot has moved closer. Acting on that old reading makes the obstacle seem farther away than it is.

Different sensors introduce different delays. A camera-based distance estimate usually takes longer than a simple range reading because the image must be rendered, transmitted, and processed by a detector.

To determine how old a measurement is, the software needs a **timestamp** and an agreed clock. A timestamp records a time associated with the data, such as when it was measured or received.

### Communication Interfaces

Robot software can communicate with a simulator through direct API calls or through messages. **Middleware** lets separate programs publish and receive messages on named channels. For example, a camera publishes images and another program subscribes to them. [ROS 2](https://docs.ros.org/) (Robot Operating System 2) is the most widely used robotics middleware. It is a set of libraries and tools that run on an existing operating system. [Isaac ROS](https://developer.nvidia.com/isaac/ros) adds GPU-accelerated ROS 2 packages. In ROS 2, **nodes** publish and subscribe to **messages** on named **topics**.

A **bridge** translates simulator data into middleware messages and back. In Isaac Sim, the ROS 2 bridge can publish images from a simulated camera to a topic as ROS 2 image messages.

However the data travels, both sides must agree on its meaning. That agreement is an **interface**: the message names, types, units, and other conventions the programs rely on.

````{only} html

```{raw} html
<figure>
  <iframe class="interactive-learning-diagram" src="../_static/interactive/communication-interfaces.html" title="Robot software, the interface and the simulator or real robot: hover or tap a part to see what it does" loading="lazy" style="display:block; width:100%; height:320px; border:0;"></iframe>
</figure>
```

````

````{only} not html

```{image} images/03-communication-interfaces.svg
:alt: Three columns joined by arrows. On the left, robot software made of ROS 2 nodes: a perception node that subscribes to images, a control node that publishes commands, and Isaac ROS GPU-accelerated packages. In the middle, the interface: the agreed names, types and units, shown with four example ROS 2 topics. /camera/image carries sensor output and /clock carries timestamps toward the software. /cmd_vel carries body-motion commands and /joint_command carries joint commands away from it. On the right, the same topics connect to either of two things. Top: Isaac Sim, where a ROS 2 bridge translates simulator data into messages and back for a simulated camera, robot and world. Bottom: a real robot with real sensors and actuators. Either way the same software runs.
:width: 100%
```

````

| Information | What the agreement must specify |
| --- | --- |
| Body-motion command | Units, reference frame, positive directions, and how long the command remains valid |
| Joint command | Joint identity, ordering if values form a list, units, and position/velocity/effort meaning |
| Sensor output | Device identity, measurement meaning, frame where applicable, and invalid-reading convention |
| Timestamp | Clock reference and whether it marks acquisition, publication, or receipt |
| Reset event | What is restored and how software discards data from the previous run |

When the simulator and real robot use the same interfaces, the same software can run on both. That doesn't guarantee identical behavior: real sensors, actuators, and timing still need to be tested.

### Practice

#### Check Your Understanding

A stop rule reads an obstacle's position directly from the simulator and passes every test. What has this test skipped?

:::{dropdown} Answer

It has skipped the path from the obstacle to the stop rule: the camera image, the detector that finds the obstacle, the distance estimate, and the delays they introduce. The test shows that the robot can stop when given perfect, immediate information. It doesn't show whether the robot can detect an obstacle soon enough. We can still use ground truth separately to grade the perception results.

:::

A robot arm uses poses from a vision system to pick up parts. In simulation, it picks every part successfully. Name two things the simulator might be providing that the real system won't.

:::{dropdown} Answer

It might provide exact part poses instead of estimates from the vision system. It might also eliminate delays between capturing an image and making a pick, along with noise and motion blur. Any of these shortcuts could hide errors that appear in the real system. We should test them before trusting the simulated success rate.

:::

#### Apply What You Learned

Extend the drive-or-stop rule to handle three cases: a valid recent detection, a stale detection, and a missing detection. Choose an age limit and specify what the robot should do in each case. Then describe a test that would show whether the software actually handles those cases differently.

:::{dropdown} {octicon}`dependabot` Agent Tutor Prompt

Copy this prompt and include your answer:

> Review my answer to this question: A mobile robot drives at 0.2 m/s and stops when a camera-based detector reports an obstacle closer than 0.5 m. Extend the drive-or-stop rule to distinguish a valid recent detection, a stale detection, and a missing detection. State your chosen age limit and the action for each case. Then describe a test that checks whether the behavior actually uses those distinctions.
>
> My answer: [paste your answer here].
>
> Check whether my age limit is justified by the robot's speed and the stopping threshold, whether each case has an action that suits it (two cases can share an action, such as stopping, if I explain why), and whether my test would fail if the software ignored the distinction. Ask for missing context rather than assuming it. Identify what I explained well, point out one gap or misconception, and ask a follow-up question that helps me improve my answer. Let me revise it before supplying a complete answer.

:::

:::{dropdown} Possible Approach

One possible age limit is 0.25 seconds. At 0.2 m/s, the robot travels 5 cm in that time. If the last measured gap was 0.5 meters, it could now be 0.45 meters, even with a stationary obstacle. We can handle each case as follows:

- **Valid recent detection:** Apply the normal rule. Drive if the reported gap is greater than 0.5 meters; otherwise stop.
- **Stale detection (older than 0.25 s):** Stop, because the robot may be closer than the old reading suggests.
- **Missing detection:** Stop as well. Continuing might be reasonable if we know the camera is working and the path is clear, but that decision needs supporting evidence.

To test the behavior, replay a far-away detection with a timestamp 0.5 seconds in the past. The robot should stop. Next, stop sending detections and check that it stops once the age limit is exceeded. Finally, send a fresh far-away detection and confirm that it drives again. If the software ignores timestamps, the first test should fail.

:::

## Key Takeaways

- Check which command level an interface expects before connecting a component.
- Give the robot software sensor observations; use ground truth to evaluate its results.
- Check timestamps so the software doesn't act on stale measurements.
- Agree on units, reference frames, clocks, joint ordering, and invalid-reading conventions at every interface.
