# What Simulation Provides

```{raw} html
:file: ../_includes/module-types/lecture.html
```

Suppose we're testing new motion-planning software on a physical robot. We change one controller parameter and run the test again. The robot behaves a little differently, but its battery charge has also dropped, and it started from a slightly different position. Which change caused the difference? We can't tell from these two runs alone.

**Predict:** How could you isolate the cause using only the physical robot?

:::{dropdown} Answer

We'd need to repeat the test while keeping the battery level and starting position the same, changing only the controller parameter. Doing that on hardware takes time, and reproducing exactly the same starting conditions is difficult. A simulator can reset those conditions for every run, making the comparison much easier.

:::

## Repeatability

**Repeatability** means starting each test from the same defined state. A reset restores more than the robot's position. The diagram shows what must be reset for a fair comparison.

If a test uses randomness, we also fix the **random seed**, the starting value of the random-number generator. The same seed gives the same sequence of random values. With the starting state and seed fixed, any difference after we change one controller parameter comes from that change, if the simulation is deterministic.

![Diagram: a box labeled Same reset lists the robot's pose and velocity, controller memory, sensor schedules, clock, pending messages and random seed. Two arrows lead from it to Run A, stop at 0.50 m, and Run B, stop at 0.45 m, with the changed value highlighted. Both runs lead to Compare gaps: the difference comes from the one change.](images/04-same-reset-one-change.svg)

Repeatability is especially useful for rare or risky situations. We can replay a scenario as often as needed and deliberately introduce faults, such as dropped sensor readings or an unresponsive motor, to check how the software responds.

## Scalability

A physical robot generally runs one test at a time, at real-world speed. Simulation offers **scalability**: we can run many copies of a scenario in parallel and, in some configurations, faster than real time.

That lets us test many combinations of speed, surface friction, and event timing. Instead of learning whether the robot succeeds in one situation, we can identify the conditions under which it fails.

The same approach helps train controllers. Thousands of simulated robots can practice simultaneously, with variations in friction and mass, so a controller learns to handle more than one exact setup. For perception, simulation can produce large sets of labeled images under different lighting conditions, data that would be costly to collect and annotate by hand.

```{figure} images/04-parallel-training-ants.jpg
:alt: A wide view of a dark floor grid covered with hundreds of identical orange four-legged ant robots, each standing in its own copy of the scene and stretching away to the horizon.
:width: 100%

Hundreds of simulated ant robots training in parallel in Isaac Lab. Each practices in its own copy of the scene at the same time, which is how thousands of runs fit on one machine.

```

```{figure} images/04-scenario-variations.jpg
:alt: Eight renders of the playroom from the same corner camera, with the Microduck at its start pose in each. The blue ball is in a different place on the mat in each render, and in four of them the floor lamp is off. A caption under each gives the ball's position and whether the lamp is on.
:width: 100%

Eight variations of the Microduck's playroom. A script placed the ball at random for each one and switched the lamp on or off. It can produce thousands more, and the same seed reproduces the same eight.

```

But more simulated tests don't make an inaccurate setup accurate. If friction or motor response is set up incorrectly, every run may repeat that error. That's why we still validate important results on the physical robot.

This **sim-to-real gap** limits what simulation can tell us. The simulation must be accurate where the task needs it, especially contact, friction, actuator response, and sensor noise. Two techniques help manage the gap:

- **Domain randomization** varies uncertain properties between runs. Because we rarely know the exact friction or motor strength, training across a range of values can make a controller or detector more robust on real hardware.

- **System identification** measures the physical robot and uses those measurements to set the simulator's parameters.

Fine-tuning with real-world data can help address differences that remain. This inverse process is referred to as real-to-sim.

## Privileged Information

A simulator knows the exact pose and velocity of every object, even when the robot's sensors can't see it. This is **ground truth**. It's also called **privileged information** because it's available to the simulator, not to the physical robot.

Collecting equivalent information in the real world takes extra work. We might use motion-capture cameras to track markers on the robot or manually label images. In simulation, that information is already available from the scene.

The figure compares one camera image with three ground-truth views of the same moment. The robot receives only the camera image in the top-left panel. The simulator generates the other views automatically.

```{figure} images/04-sensor-data-and-ground-truth.jpg
:alt: Four panels of one frame from the Microduck's head camera, looking along the mat at a blue ball close in front and a person's legs farther back. Top left, the plain camera image. Top right, a segmentation image where the ball is blue, the person orange, the crates purple and the unlabeled floor dark gray. Bottom left, a distance image shaded from yellow (near) to purple (far), labeled ball 0.42 m and person 1.70 m. Bottom right, the camera image with a box labeled ball around the ball and a box labeled person around the legs.
:width: 100%

One frame from the Microduck's head camera in its playroom, with three kinds of ground truth for the same instant. In the segmentation panel the ball is blue, the person orange and the crates purple. In the distance panel, yellow is near and purple is far. The last panel adds labeled boxes.

```

In the segmentation panel, each labeled class has a different color; unlabeled surfaces appear dark. The distance panel colors pixels by their distance from the camera. These distances are measured to visible surfaces, not object centers, so they can be slightly shorter than center-to-camera distances.

We can use ground truth in four ways:

- **Evaluate:** Compare a robot's estimated distance with the ground-truth distance to measure its error.

- **Label:** Generate training annotations automatically. Segmentation masks identify the pixels belonging to each object; bounding boxes mark objects with rectangles.

- **Debug:** Determine whether a failure came from missing sensor information or a poor decision made using available information.

- **Train:** Train a policy using the ground-truth data as a critic.

The physical robot has sensor readings, not ground truth. When we test perception, we use ground truth to **evaluate** the result, not as an input to the robot's software. Otherwise the test bypasses the sensors the real robot relies on and can give misleadingly good results.

### Practice

#### Check Your Understanding

A mobile robot pushes a box across the floor. You run 500 simulated pushes, varying the box's mass and the floor's friction. Each push starts from the same reset state apart from those two values, and you log the box's exact pose after each one. Which of the three advantages (repeatability, scalability, privileged information) are you using? What can't these results tell you?

:::{dropdown} Answer

All three. **Scalability** lets us run 500 pushes with different masses and friction values. **Repeatability** gives each test the same defined starting state, apart from the properties we're varying. The box's exact pose is **privileged information**. These results show what happens in the simulation; they don't establish how accurately it represents the physical robot, box, or floor. Even if the chosen ranges cover real-world values, we'd still need hardware validation.

:::

An object detector trained on simulated images labels every object perfectly in simulation. What would you check before trusting it on a real robot's camera?

:::{dropdown} Answer

Test the detector on real camera images, including different lighting, motion blur, distances, and partially visible objects. Simulation can provide perfect ground-truth labels, but that doesn't guarantee the detector will perform well on real images.

:::

#### Apply What You Learned

Pick a test you'd normally run on a physical robot, such as checking that a mobile robot stops short of an obstacle. Describe how you'd use each of the three advantages in simulation, and name one thing you'd still check on the real hardware.

:::{dropdown} {octicon}`dependabot` Agent Tutor Prompt

Copy this prompt and include your answer:

> Review my answer to this question: Pick a test you'd normally run on a physical robot, such as checking that a mobile robot stops short of an obstacle. Describe how you'd use each of the three advantages of simulation (repeatability, scalability, privileged information), and name one thing you'd still check on the real hardware.
>
> My answer: [paste your answer here].
>
> Check whether I used repeatability to change one factor at a time, scalability to cover a range of conditions, and privileged information to evaluate or label rather than as software input when the test is meant to exercise sensing. Check that the physical check I named addresses a limit of the simulation. Ask for missing context rather than assuming it. Identify what I explained well, point out one gap or misconception, and ask a follow-up question that helps me improve my answer. Let me revise it before supplying a complete answer.

:::

:::{dropdown} Possible Approach

For the stopping test, **repeatability** lets us reset the robot's pose, velocity, controller memory, clock, and random seed before each run. We can then change only the stopping threshold and compare the resulting gaps. **Scalability** lets us test hundreds of combinations of speed, floor friction, and obstacle position to find cases where the robot stops too late. With **privileged information**, we measure the true stopping gap without supplying that value to the robot's control software.

We'd still measure the stopping gap on real hardware, using the actual floor and sensor. Simulated friction, motor response, and sensing delay may not match reality.

:::

## Key Takeaways

- **Repeatability:** Reset the starting state and change one factor at a time for meaningful comparisons.

- **Scalability:** Explore many conditions efficiently, then validate important findings on hardware.

- **Privileged information:** Use ground truth for evaluation, labeling, and debugging, not as a shortcut around the sensors being tested.
