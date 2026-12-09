# Simulating Physics and Time

```{raw} html
:file: ../_includes/module-types/lecture.html

```

````{only} html

```{raw} html
<figure>
  <iframe class="interactive-learning-diagram" src="../_static/interactive/simulation-step-overview.html" title="Overview: the physical setup feeds every step of the run; select a part to see which section covers it" loading="lazy" style="display:block; width:100%; height:418px; border:0;"></iframe>
  <span class="visually-hidden">Parts: <a href="#objects-and-forces">Objects and Forces</a>, <a href="#mass-and-inertia">Mass and Inertia</a>, <a href="#collisions-and-contact">Collisions and Contact</a>, <a href="#actuators">Actuators</a>, <a href="#parameters-and-state">Parameters and State</a>, <a href="#time-steps">Time Steps</a>, <a href="#update-rates">Update Rates</a>, <a href="#rendering-and-time">Rendering and Time</a>, <a href="#initialization-pause-and-reset">Initialization, Pause, and Reset</a>.</span>
</figure>
```

````

Imagine commanding a loaded mobile robot to stop. In one simulation, it stops within a short distance. In another, its wheels skid and it slides much farther. The robot software and stop command are identical. So why are the results different?

The simulations use different physical properties. They may assign different values to the robot's mass, motor limits, wheel grip, or physics update rate. Each choice affects how the robot moves.

**Predict:** A motor can produce only a limited amount of **torque** (turning force). What happens if stopping quickly requires more torque than the motor can provide?

:::{dropdown} Answer

Each motor produces its maximum available torque, but no more. The robot slows down less quickly than commanded and travels farther before stopping. A simulation that ignores the limit may predict a short stop the real robot cannot achieve.

:::

## Physical Behavior

The diagram below highlights the parts of the physical setup that this section covers.

````{only} html

```{raw} html
<figure>
  <iframe class="interactive-learning-diagram" src="../_static/interactive/simulation-step-overview.html?focus=physical" title="Physical behavior: the four parts of the physical setup that feed every physics step; select one to see which section covers it" loading="lazy" style="display:block; width:100%; height:174px; border:0;"></iframe>
  <figcaption>The physical setup's four parts feed every physics step. <span class="visually-hidden">Parts: <a href="#objects-and-forces">Objects and Forces</a>, <a href="#mass-and-inertia">Mass and Inertia</a>, <a href="#collisions-and-contact">Collisions and Contact</a>, <a href="#actuators">Actuators</a>. Context: <a href="#executing-the-simulation">Executing the Simulation</a>.</span></figcaption>
</figure>
```

````

We now have the objects' shapes and the joints that let a robot's parts move.

To work out how those objects move and what happens when they touch, we need to add physical properties to the objects.

In a robot simulation, a link moves because of gravity, actuator torque, contact, and friction. Mass and inertia decide how the link responds to them. The subsections below cover how bodies are treated and their mass, then contact and actuators.

### Objects and Forces

In a physical simulation, a **dynamic body** has motion calculated from forces and the constraints imposed by connections and contact. A robot's links are typically dynamic bodies, because we'd want to study their physical response. Objects a robot may interact with are also typically dynamic bodies.

We can treat the floor, walls and heavy fixtures as **static**, so they remain fixed. That's a useful approximation when the robot only moves past them. It would be unsuitable for an object the robot must push across the floor.

Another option is prescribed, or **kinematic**, motion. We provide an object's movement directly rather than calculate it from forces. A conveyor belt or a door that opens on a schedule may use kinematic motion to follow a specified path. Body types interact with each other in different ways. For instance, a dynamic body bumped by a kinematic object will respond to the contact, and the kinematic object will continue on its path.

```{figure} videos/02-static-kinematic-dynamic-v2.mp4
:alt: High three-quarter view of three objects side by side at the same depth, each with its own green bar in front, and each labeled in the video. The gray wall on the left is labeled "static". The blue block in the middle is labeled "kinematic". The yellow box on the right is labeled "dynamic". All three bars slide forward at the same speed. The left bar stops against the wall, which doesn't move. The middle bar presses on the blue block while it keeps sliding sideways along its own path. The right bar shoves the yellow box, which slides away ahead of it.

Three green bars push into three objects. The static wall stays put, the kinematic block keeps to its own path, and the dynamic box is shoved.

```

Static, kinematic, and dynamic describe how an object moves. Whether it collides depends on its collision properties and geometries. A static wall still blocks the robot. An object used only for display may have no collision or dynamic representation at all.

### Mass and Inertia

Each dynamic body needs a mass, a center of mass, and a **rotational inertia**. Mass describes how hard it is to change the body speed. Rotational inertia describes how hard it is to change its rotation.

With the applied forces and torques, these properties determine the body acceleration. A heavier box slides off more slowly after the same push.

```{figure} videos/02-same-push-two-masses.mp4
:alt: Seen from above, two cubes of the same size sit side by side on a light floor with white distance lines. The upper cube is amber and labeled 1 kg. The lower cube is blue and labeled 4 kg. A short green arrow marks the push on each cube while it acts. The amber cube slides away quickly and ends far down the floor. The blue cube moves off slowly and covers about a quarter of that distance.

Two identical boxes get the same push. The 1 kg box picks up more speed than the 4 kg box and slides farther.

```

Rotational inertia depends on how the mass is distributed, so a hollow ball and a solid ball of the same mass respond differently to the same spin.

```{figure} videos/02-hollow-vs-solid-ball.mp4
:alt: Two balls of the same size start side by side at the top of a gray ramp. The blue ball is labeled solid and the amber ball is labeled hollow. A caption gives the solid ball's inertia as 2/5 m r squared and the hollow ball's as 2/3 m r squared. The Property panel shows the diagonal inertia of each ball. Both balls roll down the ramp without sliding. The solid ball gets ahead and reaches the flat floor first, and the hollow ball trails behind it.

Two balls with the same mass and radius roll down the same ramp. The solid ball has the smaller rotational inertia, so it picks up speed faster.

```

Each link of a robot carries its own mass properties. Simulators often estimate them from geometry and density, so they need checking. A link with a missing or implausible mass can make a robot move in ways that look like a controller bug. Simulators typically include UI elements that allow you to inspect these properties, like in the video above.

### Collisions and Contact

**Collision detection** works out which objects are touching or overlapping.

It uses the configured collision shapes, which may be simpler than the visible geometry.

The physics engine then calculates a **contact response**, using its **contact model** of how touching objects resist penetration, slide, or rebound. The floor's support of a robot through its wheels is a contact interaction even when no impact occurs.

```{figure} videos/02-contact-points-resting.mp4
:alt: A cream-and-orange Microduck, tipped on its side, drops onto a pale floor plate. Thin green outlines trace its collision shapes. When it lands, small red dots appear on the floor where its head shell, and the tips of its legs, touch the plate. It settles in a moment and then rests on its side with the red dots still marking the contact.

The Microduck lands on the floor and rests there. Green outlines are its collision shapes, and red dots mark where those shapes touch the floor.

```

Contact calculations are approximate, so we may see objects sink into each other a little. Real objects deform on contact, but a simulator typically treats bodies as rigid and corrects a small overlap instead. If the overlap looks like more than that, we check the collision properties and geometries, as well as contact settings.

If a robot passes through an object it should hit, we start by checking that both collision shapes exist and are set up to interact. That's the most common cause.


Links joined together often overlap by design, so simulators usually let us disable collisions between neighboring links. Whether one part of a robot can collide with another, known as self-collision, is a setting to choose deliberately.

### Actuators

An **actuator** produces physical motion, such as a motor turning a joint, and its **actuator model** connects a command to a physical effect. A simulator may accept a requested joint position, velocity, or force/torque, depending on how the actuator model and controller are configured.

A position-controlled joint drive has two **gains**. **Stiffness** describes how hard it pulls toward the target angle, and **damping** describes how strongly it resists moving fast. At each physics step, the drive combines them into a torque:

```{math}
\tau = k\,(\theta_{\text{target}} - \theta) - d\,\dot{\theta}
```

Here {math}`k` is the stiffness, {math}`d` is the damping, {math}`\theta` is the joint angle, and {math}`\dot{\theta}` is its angular velocity. The drive caps {math}`\tau` at its maximum force. With a torque command, the drive specifies the effort directly.

![Diagram: a command (target position, velocity, or torque) goes to the joint drive, where stiffness pulls toward the target and damping resists fast motion, up to a maximum force, and the joint moves toward the target. With stiffness and damping at 0, nothing drives the joint and it folds under gravity. A real motor adds speed-dependent torque, gear play, friction, delay and heating.](images/02-actuator-chain.svg)

A real actuator is more complex. Its torque falls as speed rises. Voltage and current limit it. It has gear play, friction, command delay, and heating. A simulated drive is a spring and damper with a maximum force, so it responds faster and more cleanly than the hardware. Gains that hold a pose in simulation can sag, oscillate, or overheat on the real robot. Datasheet limits in the actuator model narrow this gap but do not close it.

Holding every joint at its target does not make every robot stable. A drone or a two-wheeled balancing robot falls unless a controller keeps adjusting its motors from sensor readings.

The clip below shows what the motors contribute on their own. The robot's body is fixed to a stand so it can't move. While the motors hold the pose, every joint stays put. When their stiffness and damping drop to zero, nothing drives the joints, and they fold under gravity.

```{figure} videos/02-servos-hold-then-limp.mp4
:alt: The cream-and-orange Microduck is fixed to a stand at its body, captioned Servos holding the pose. For three seconds its servos hold the default pose, legs slightly bent and head level. The caption changes to Stiffness set to 0: joints go limp, every drive's stiffness and damping drop to zero, the head swings forward and down until it hangs beside the legs, and the knees fold under the body's weight.

The Microduck on a stand. Its servos hold the pose for three seconds, then their stiffness and damping drop to zero and the joints go limp.

```

Damping decides how a joint arrives at its target. In the video below, we demonstrate different levels of damping on the robot joints.

```{figure} videos/02-damping-underdamped-critical-overdamped.mp4
:alt: Three cream-and-orange Microducks stand side by side, each fixed at the body, and each tips its head forward by the same 40 degrees. The left duck is labeled Underdamped: its head swings past the target, bounces back and rings before it settles. The middle duck is labeled Critically damped: its head reaches the target quickly and stops without overshooting. The right duck is labeled Overdamped: its head creeps slowly toward the target and is still arriving when the clip ends.

Three copies of the same Microduck head joint step to the same target. Low damping overshoots and rings, critical damping settles cleanly, and high damping creeps.

```

A command effect depends on the whole chain from controller to contact. Depending on the controller, a zero-speed command to a mobile robot might lock the wheels at once or ramp them down over a second. If the simulated drive is idealized, the zero-speed command can stop the robot instantly, which no real-world drivetrain can do.

### Practice

#### Check Your Understanding

Suppose we double a box's mass in the setup, and a mobile robot's push still sends it the same distance across a warehouse floor. Does that prove mass doesn't matter? What would you inspect first?

:::{dropdown} Answer

It doesn't prove that. For the same push, a heavier box should leave the robot more slowly and slide less far. We should first check that the mass the simulator uses really changed, since the value may be set on the wrong object, or another setting (such as a density) may override it. Then we should check that the push was the same. A robot that stays in contact longer, or a controller that pushes harder, can make up the difference.

:::

A robot arm holds its pose perfectly in simulation with gains you set very high, but the real arm sags under the same load. What did the setup most likely leave out?

:::{dropdown} Answer

The setup most likely left out the actuators' limits. Very high gains in simulation let a joint apply as much torque as it needs, while the real motors have a torque cap, plus friction, gear play, and delay. If we add the motors' torque limit to the setup, the simulated arm should sag too. Any remaining difference points to effects the setup still leaves out.

:::

#### Apply What You Learned

A mobile robot's wheels turn at the commanded speed while the robot barely moves forward. Propose two different causes involving the physical setup.

For each, name a property or measurement you would inspect. Explain why commanding a faster speed would not, by itself, identify the cause.

:::{dropdown} Possible Approach

Too little grip could let the wheels spin in place. Inspect contact and friction settings, and compare how far the wheels turned with how far the robot traveled. A constraint could also prevent the body from moving, so check whether it is unintentionally fixed to the world, for example to a stand used for an earlier test.

A faster speed makes the wheels turn faster under either cause while the robot still lags, so it can't tell the two apart. Raising the friction coefficient for one test run does. Slipping wheels now grip better, so the robot travels farther for the same wheel rotation. A body fixed to the world stays where it is whatever the friction. Restore the original coefficient afterward.

:::

## Executing the Simulation

````{only} html

```{raw} html
<figure>
  <iframe class="interactive-learning-diagram" src="../_static/interactive/simulation-step-overview.html?focus=execution" title="Executing the simulation: how each physics step turns the current state into the next one; select a part to see which section covers it" loading="lazy" style="display:block; width:100%; height:341px; border:0;"></iframe>
  <span class="visually-hidden">Parts: <a href="#parameters-and-state">Parameters and State</a>, <a href="#time-steps">Time Steps</a>, <a href="#update-rates">Update Rates</a>, <a href="#rendering-and-time">Rendering and Time</a>, <a href="#initialization-pause-and-reset">Initialization, Pause, and Reset</a>. Context: <a href="#physical-behavior">Physical Behavior</a>.</span>
</figure>
```

````

We've described the world and chosen how its objects respond physically. When a simulation runs, the simulator has to advance that world through time while coordinating commands, measurements, and images. Coordinating the updates of all the information is non-trivial; we'll explore how that works next.

### Parameters and State

A robot's link lengths and masses describe the robot itself. We'll call these **robot parameters** and hold them fixed during an experiment. We can change them between experiments when testing another configuration.

The robot's position, orientation, velocity, and joint angles change during a run. Together they make up its **state**. A simulator uses robot state, along with the robot parameters and other inputs, to compute the next state. The same pose with a different velocity can lead to a different outcome, so motion already underway counts too.

````{only} html

```{raw} html
<figure>
  <iframe class="interactive-learning-diagram" src="../_static/interactive/parameters-and-state.html" title="Robot parameters and state feeding one physics step: select a part to see what it does" loading="lazy" style="display:block; width:100%; height:320px; border:0;"></iframe>
</figure>
```

````

````{only} not html

```{image} images/02-parameters-and-state.svg
:alt: Five boxes joined by arrows. On the left, three inputs feed a Physics step box: Robot parameters (link lengths and masses, fixed during an experiment, outside the loop), Other inputs (commands), and State (position, orientation, velocity, and joint angles). The Physics step outputs the Next state, and a dashed arrow carries the Next state back into State for the following step. A dashed note at the top right says that a repeat run also restores state outside the physics engine: controller memory and pending messages.
:width: 100%
```

````

To repeat the experiment from the same starting condition, we'll also need to restore state outside the physics engine. A controller may remember earlier measurements and its own last command. A communication interface may hold messages awaiting delivery.

### Time Steps

A **time step** is an interval over which the simulator advances its calculation. Simulators usually use a **fixed time step**, so every step covers the same amount of simulated time, which helps keep a run repeatable.

At each step, a physics engine uses the robot parameters, current state, and applied inputs to compute an updated state. **Numerical integration** is how it does this: it approximates continuous motion by adding up small changes over discrete steps.

To see what an update means, we will use a deliberately simple example. A point moves along a line at a constant 0.2 meters per second, and we ignore acceleration, contact, and actuator behavior. With a step of 0.1 seconds, the update rule is the simplest form of numerical integration:

`next position = current position + speed * time step`.

Each step adds 0.2 m/s * 0.1 s = 0.02 m.

![Timeline at 0.0, 0.1, 0.2 and 0.3 s. Each step moves the point 0.02 m, using next position = current position + speed times time step, with speed 0.2 m/s and a time step of 0.1 s.](images/02-time-step-update.svg)

Simulating a real robot's motion takes more work. Its speed can change during a step. The engine also has to account for forces and contact wherever the robot touches the world. So the physics algorithm and step size have to suit the robot.

A smaller step means more updates over the same simulated duration. That can improve both accuracy and **stability**. A calculation is stable when small errors die out from step to step instead of growing.

```{figure} videos/02-time-step-stack.mp4
:alt: Two identical stacks of five boxes stand side by side, a heavy yellow box on four light blue boxes. The left stack is labeled "120 Hz step" and the right stack "30 Hz step". When the simulation starts, the left stack stays standing. The right stack starts to lean, then folds and falls apart, and the boxes come to rest scattered on the floor.

Two identical stacks, a heavy box on four light boxes, run the same physics at different step sizes. At 120 Hz small errors die out and the stack stands. At 30 Hz each step lets the heavy box sink farther into the light boxes than the solver can correct. The solver then pushes the light boxes apart with extra speed, so the errors grow until the stack collapses.

```

### Update Rates

A controller may issue commands less frequently than the physics engine advances the world, and a sensor may provide a new measurement less frequently still. **Frequency**, measured in hertz (Hz), gives the number of updates per second. The intervals in the next example are in simulated seconds, measured on the simulated world clock.

Each controller update follows the same loop. The controller reads the latest sensor measurements and chooses a command. The simulator applies that command, then advances physics until the next controller update is due.

For example, a mobile robot has a controller that runs at 50 Hz, physics that advances at 200 Hz, and a camera that sends a new image at 10 Hz.

| Activity | Interval | Frequency |
| --- | --- | --- |
| Physics advance | 0.005 s | 200 Hz |
| Controller update | 0.02 s | 50 Hz |
| Camera image | 0.1 s | 10 Hz |

Physics runs fastest because contacts and stiff joints need small time steps to stay stable. The controller rate is typically set the same as the real robot's control loop. The camera runs slowest because rendering each image is expensive. Each rate is a trade-off between accuracy and speed. A faster rate is more accurate, but each simulated second takes longer to compute.

![Timeline over 0.1 s with three lanes. Physics ticks every 0.005 s (200 Hz), the controller every 0.02 s (50 Hz), and the camera once per 0.1 s (10 Hz). Four physics steps fit in each controller update, and five controller updates fit between camera images. At the last controller update before the next image, the image is 80 ms old.](images/02-update-rates.svg)


A simulated controller usually runs on an ideal schedule, whereas real hardware adds variable latency and can miss deadlines. If these timing affects the simulation, a typical strategy to combat this is to introduce artificial latency into the simulation. In a similar vein, identical repeat runs are guaranteed only when the simulator is deterministic and the version, configuration, seeds, and inputs are unchanged. Factors like GPU physics and multithreading may introduce some amount of non-deterministic behavior, so it's important to verify determinism in the simulation.

### Rendering and Time

**Rendering** produces an image from the scene. We might render a view for a person to watch, an image for the robot's camera, or both. These images follow their own update schedules, separate from the physics rate.

Most simulators can run without an on-screen display, a setup called **headless** mode, while still rendering images whenever a simulated camera needs them. If none of the experiment's sensors need rendered images, the simulator can skip rendering entirely. While cameras need rendering, other sensors, like a tilt sensor, get their readings directly from the physics state.

````{only} html

```{raw} html
<figure>
  <iframe class="interactive-learning-diagram" src="../_static/interactive/what-needs-rendering.html" title="What needs rendering: hover or tap a part to see what it does" loading="lazy" style="display:block; width:100%; height:425px; border:0;"></iframe>
</figure>
```

````

````{only} not html

```{image} images/02-what-needs-rendering.svg
:alt: A scene on the left feeds a renderer, which makes images for two possible users. One is an on-screen view for a person to watch, which headless mode removes. The other is a simulated camera sensor, which still gets images in headless mode. If no sensor needs images, the renderer is skipped entirely. Below, a tilt sensor reads the physics state directly, with no rendering. At the bottom, two lanes of ticks show physics ticks and rendering ticks that follow a separate schedule.
:width: 100%
```

````

**Simulated time** is time in the simulated world. **Wall-clock time** is the time that passes while the computer performs the work. If ten simulated seconds take twenty wall-clock seconds, the run advances at half real-time speed. Its **real-time factor** is 10 / 20 = 0.5.

Because a simulation can run slower than real time without changing its results, we can afford expensive physics or rendering, and pause to inspect a moment.

More rendering work slows a run, but it does not change the simulated motion if the schedule and inputs stay the same. Software that uses wall-clock deadlines is different. The simulator and that software must agree on one clock, also during pauses and resets.

### Initialization, Pause, and Reset

**Initialization** sets up everything the run needs before the first time step. That typically means placing the robot, setting its initial velocity, and choosing initial joint angles. It also means preparing the controller and obtaining valid initial observations.

If a robot starts with its wheels sunk into the floor, the simulator pushes them out, and the robot may hop or lurch. We inspect the starting configuration and decide whether the settling period belongs to initialization or to the measured experiment.

A pause usually stops simulated time and keeps the current state, so the run can continue from that point. A **reset** establishes a starting condition for another run. The controls vary across applications. On these pages, reset means restoring the physical state, controller memory, sensor schedules, clock, and pending messages. If we use randomness, we'll also record how its generator is initialized.

````{only} html

```{raw} html
<figure>
  <iframe class="interactive-learning-diagram" src="../_static/interactive/execution-lifecycle.html" title="Initialization, pause, and reset: select a stage of the run to see what it sets, keeps, or restores" loading="lazy" style="display:block; width:100%; height:322px; border:0;"></iframe>
</figure>
```

````

````{only} not html

```{image} images/02-lifecycle-strip.svg
:alt: A left-to-right strip of five stages. 1 Initialize sets robot placement, initial velocity and joint angles, and prepares the controller and the first observations. 2 Step uses the parameters, current state and applied inputs to compute the updated state, and repeats. 3 Pause or resume stops simulated time and keeps the current state, so the run continues from that point. 4 Reset restores the physical state, controller memory, sensor schedules, clock and pending messages, and records how the random generator is initialized. 5 Next run starts from the starting condition the reset established. Two warnings sit under Reset: restoring the pose while the robot is still moving is not the same initial condition, and neither is restoring the physics while an external controller keeps sending commands from the previous run.
:width: 100%
```

````

Restoring the robot's pose while leaving it moving is not the same initial condition. Nor is restoring the physics while an external controller continues sending commands from the previous run.

### Practice

#### Check Your Understanding

A mobile robot's controller runs at 50 Hz over 200 Hz physics. If we lower physics to 100 Hz and change nothing else, how many physics steps happen per controller update, and what might change in how the robot moves?

:::{dropdown} Answer

Two steps happen per controller update, down from four. Each physics step now covers twice as much time, so wheel contact is resolved more coarsely. A wheel can sink further into the floor before the engine pushes back. It can also slip where it used to grip. The motion may look jittery or drift, even though the controller and its commands are unchanged.

:::

A robot camera updates at 10 Hz and its controller runs at 50 Hz. The robot drives toward a wall at 0.5 m/s. An obstacle appears just after a camera image is captured. How long until the controller can first act on an image that shows it, and how far does the robot travel in that time? Would a faster controller help?

:::{dropdown} Answer

The next image arrives 0.1 s later, so the controller cannot act on the obstacle sooner, and the robot travels 0.5 m/s * 0.1 s = 0.05 m. A faster controller would not help, because it would only reuse the same old image. A faster camera would. A real system would add more delay from transmission and processing.

:::

#### Apply What You Learned

Two runs start a robot arm in the same pose, holding the same part. In one it drops the part at once, and in the other it holds on. List three values or conditions you would compare before concluding that the physics calculation is inconsistent. Include something outside the robot's pose.

:::{dropdown} {octicon}`dependabot` Agent Tutor Prompt

Copy this prompt and include your answer:

> Review my answer to this question: Two runs start a robot arm in the same pose, holding the same part. In one it drops the part at once, and in the other it holds on. List three values or conditions I would compare before concluding that the physics calculation is inconsistent. Include something outside the robot's pose.

>

> My answer: [paste your answer here].

>

> Check whether I considered state beyond pose (such as joint velocities, the part's velocity, or the part overlapping the gripper fingers at the start), controller memory or pending messages, and the clock, time step, or random seed. Ask for missing context rather than assuming it. Identify what I explained well, point out one gap or misconception, and ask a follow-up question that helps me improve my answer. Let me revise it before supplying a complete answer.

:::

:::{dropdown} Possible Approach

Start with state beyond the pose. Compare each joint's velocity and the part's velocity at the start. Check whether the part begins slightly inside the gripper's fingers, which makes the solver push it out. Then look at the controller, including whether it kept its last command or other memory from an earlier run, and whether a command was still waiting to be delivered.

Outside the robot, compare the clock and time step each run used, and the random seed if anything is randomized. If all of these match and the runs still differ, then we can suspect the physics calculation.

:::

## Key Takeaways

- The actuator model decides what motion a command produces.

- Mass, contact, and friction are physical inputs. Check them when a result looks wrong, and treat simulated contact as an estimate of the real robot.

- Drones and balancing robots need a controller that keeps correcting their motors, even when every joint holds its target.

- Physics, controllers, and sensors can update at different rates, so a controller may act on an older measurement.

- A repeatable run needs more than the robot's pose: velocity, controller memory, the clock, and pending messages all need restoring.
