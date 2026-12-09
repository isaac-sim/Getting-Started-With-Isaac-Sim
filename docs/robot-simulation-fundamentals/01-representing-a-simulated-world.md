# What Is a Robot Simulator?

```{raw} html
:file: ../_includes/module-types/lecture.html
```

Before a simulator can calculate how a robot behaves, it needs a description of the world. We call it the **scene description**. It identifies the robot, its environment, and what its sensors measure. The simulator combines it with starting conditions and settings to produce results.

**Predict:** We want to know whether a mobile robot stops before it reaches an obstacle. Which of these does the scene description need: the robot's color, its wheel and motor dynamics, a collision shape for the obstacle, or the room's lighting?

:::{dropdown} Answer

The scene description needs the wheel and motor dynamics, and something that senses the obstacle.

The wheels and motors decide how the robot moves and stops, and the sensing decides when it starts to stop. The obstacle's collision shape matters once the test checks whether the robot touches it. The color can wait. Lighting matters only if a camera does the sensing, and we come back to that under [Choosing Fidelity](#choosing-fidelity).

:::

## Representing a Physical System

Any simulation **represents** selected parts of a real system and the relationships between them. For a robot, that can be its dimensions, its joints, and how it responds to commands. For its environment, that can be a floor, walls and the objects it works with.

A **simulation** uses that representation to calculate outcomes under chosen conditions. A **robot simulator** is software that runs a virtual robot in a virtual environment. It calculates how the robot moves and what its sensors would measure.

## Supporting Robot Development

Simulation lets us compare designs and test software before putting a real robot at risk. Because it calculates both motion and sensor readings, the same virtual robot can support design experiments, software tests, and training-data generation.

## Simulator Components

A simulator does more than display a 3D scene. Several systems work together to describe the world, calculate motion, produce sensor readings, and communicate with robot software. Their roles are similar even when applications organize them differently:

| Component | Responsibility |
| --- | --- |
| Scene description | Describes the robot, its environment, the objects in it, and their relationships |
| Physics engine | Calculates motion and physical interactions under the chosen physical properties |
| Renderer | Produces images from a viewpoint using geometry, lighting, and surface appearance |
| Sensor models | Produce measurements such as a camera image, a lidar scan or a tilt reading from the robot's body |
| Execution system | Coordinates updates and advances the simulation |
| Software interfaces | Accept commands and expose measurements and other results |

We give each object two shapes. The renderer draws its visual geometry, and the physics engine uses its collision geometry, a separate and often simpler shape.

````{only} html

```{raw} html
<figure>
  <iframe class="interactive-learning-diagram" src="../_static/interactive/simulator-components.html" title="Anatomy of a robot simulator: select a component to explore its role" loading="lazy" style="display:block; width:100%; height:361px; border:0;"></iframe>
</figure>
```

````

The robot's behavior comes from its **software**, which receives measurements and chooses commands. In the diagram above, that software runs as a separate program and connects through the software interfaces. Commands can also come from inside the simulator, such as a script or a scenario that moves the robot.

The simulator has two jobs at that boundary. It must calculate the measurements the software receives. It must also calculate how the robot responds to the commands the software sends.

## Inputs and Outputs

A **run** is one execution of the simulation, from its first step until we stop it. Before a run, we supply the scene description, starting conditions, and settings needed to execute it. During the run, commands can arrive from robot software or from a person controlling the robot.

The outputs can include the robot's position and speed, contact information, sensor measurements, and rendered camera frames. We record them to evaluate the run. A video shows what happened. A record of position and speed shows exactly when.

When you inspect a simulated scenario, you have the potential to access more information than the robot brain does. An overhead visual might show an object just outside the robot camera's field of view. To figure out whether the robot could sense it, look at a frame from the robot's own camera.

## Choosing Fidelity

**Fidelity** describes how closely a simulation reproduces the real world. The more faithfully we represent a robot, its surroundings, and the way they interact, the more confidently we can use simulation to understand what might happen in reality.

Fidelity goes beyond making a scene look realistic. A simulation can have convincing lighting and materials while still simplifying how objects move, how sensors behave, or how quickly a robot responds. There are four important areas to consider:

- **Visual fidelity:** How closely the simulated camera view matches the real world, including materials, lighting, shadows, reflections, and camera behavior.
- **Physical fidelity:** How realistically objects move and interact, from a robot swaying as it walks to a wheel slipping on the floor.
- **Sensor fidelity:** How accurately simulated sensors reproduce real measurements, including noise, errors, and limitations.
- **Timing fidelity:** How closely the simulation captures real-world delays in sensing, processing, and responding.


Different aspects of fidelity contribute to different parts of a simulation. For example, realistic lighting and camera behavior help us evaluate how a robot recognizes obstacles, while accurate physics and timing help us understand how it moves and responds. For some simulations, it's important to consider all four, while others may focus on the one or two that matter.

```{figure} videos/01-fidelity-newton-viewer-vs-rtx.mp4
:alt: Two views of the same Microduck walking past a blue post, a red cube and a yellow ball on a teal rug. In the left view, labeled Newton viewer (OpenGL), the surfaces are flat colors with no cast shadows. In the right view, labeled RTX render, the duck and props cast soft shadows and the rug and floor shade with the light. The duck takes the same steps at the same moments in both views.

We give both viewers the same walk and camera. RTX (ovrtx) adds soft shadows and shading the flat view lacks.

```

Improving fidelity brings simulation closer to reality and gives us greater confidence in the results. But higher fidelity also requires more computation. By focusing resources on the areas that matter most, we can build simulations that capture important real-world behavior without spending computation on unnecessary detail.

## Practice

### Check Your Understanding

A robot stops for an obstacle in a scene with photoreal lighting. Its software was given the obstacle's exact position by the simulator. Has this test shown that the robot's camera detector can see the obstacle?

:::{dropdown} Answer

It hasn't shown that. The software was handed the obstacle's position, so it never needed camera images, and the detector played no part in the run. The lighting could help when we test the detector. Only a test that feeds the detector camera images can show whether it recognizes the obstacle.

:::

A teammate leaves an obstacle without a collision shape to save time. For which test does that not matter, and for which does it?

:::{dropdown} Answer

It makes no difference for testing whether a camera detector sees the obstacle, or for a stop that triggers on what the robot senses, because neither depends on contact. It matters as soon as the test checks whether the robot physically reaches the obstacle. Without a collision shape, the robot passes straight through it.

:::

### Apply What You Learned

You want to test whether a mobile robot stops before it reaches an obstacle.

Name two scene details you need, one you could initially simplify, and one output you would use to judge the result. Explain the connection between each choice and your question.

:::{dropdown} {octicon}`dependabot` Agent Tutor Prompt

Copy this prompt and include your answer:

> Review my answer to this question: I want to test whether a mobile robot stops before it reaches an obstacle. Name two scene details I need, one I could initially simplify, and one output I would use to judge the result. Explain the connection between each choice and my question.

>

> My answer: [paste your answer here].

>

> Check whether the details I said I need could change when or where the robot stops (such as how its wheels and motors respond to a stop command or the measurement that triggers the stop), whether the detail I simplified leaves the stopping result unchanged (such as shadows, reflections, or surface textures), and whether my output shows when or where the robot stopped (such as a speed or position record). Ask for missing context rather than assuming it. Identify what I explained well, point out one gap or misconception, and ask a follow-up question that helps me improve my answer. Let me revise it before supplying a complete answer.

:::

:::{dropdown} Possible Approach

One answer: we need the wheels, the motors that drive them, and the friction between wheels and floor, because they decide how far the robot travels after the stop command. We also need the obstacle's position, or a sensor that measures it, because that's what triggers the stop. The lighting and surface textures can stay simple at first, as long as the stop doesn't depend on camera images. To judge the result, we can record the robot's position and speed over time, then read off the gap between the robot and the obstacle once its speed reaches zero.

:::

## Key Takeaways

- Pick the scene details that could change the answer to your test, and write down your assumptions.
