# Choose Your Path

```{raw} html
:file: ../_includes/module-types/lecture.html
```

So far, we've learned our way around Isaac Sim using simple objects. Now it's time to bring in a real robot.

Most robotics projects start with [files that describe a physical robot](https://www.onshape.com/en/blog/robotics-development-cloud-native-cad-simulation-ptc-onshape-nvidia-isaac-sim). Before we can simulate it, we need to turn those files into an asset with the right joints, mass, collisions, and other physical properties.

In this lesson, you'll choose between two ways to do that. Both lead to the same result: your own Microduck simulation asset, which you'll use throughout the rest of the course.

## Meet the Microduck

Until now, we've worked with a cube. From here on, we'll use **[Microduck](https://pollen-robotics.com/microduck/)**, a 25 cm tall walking robot from Pollen Robotics.

Microduck has 14 joints: five in each leg and four in its neck and head. Each joint is powered by a ROBOTIS XL330-M288-T servo, a small motor with a built-in position controller. The robot also has a head camera, a time-of-flight sensor, and two IMUs.

![Microduck standing on a light floor: a white shell, orange beak and soles, black servos, and a yellow camera ring on its head.](images/04a-my-duck.png)


We'll bring Microduck into Isaac Sim using two different approaches. Before choosing one, let's look at the files each approach starts with.

## Robot Descriptions

A **CAD model** records the shape of each part and how the assembly fits together. Some CAD formats and tools also store joints, mates, and material data. What a simulator still needs is often missing or incomplete: joint drives, collision shapes, and accurate mass properties.

To simulate a robot, we need to know how its parts move, where they collide, and how their joints are driven. Isaac Sim can compute mass from collider volume and a default density, but measured masses give more realistic motion.

One of the most common robot description formats is **URDF** (Unified Robot Description Format), an XML format widely used in ROS. It describes a robot as links connected by joints.

URDF isn't the only robot description format. **MJCF**, the XML format used by MuJoCo, can also describe a robot's joints, actuators, and sensors.

Each format has trade-offs. URDF files often carry estimated inertias and simplified collision shapes. Accurate CAD can be just as useful, and it's sometimes the only source when no URDF exists.

For Microduck, we'll explore two routes:

- **URDF Import:** Import the robot's URDF into Isaac Sim, configure the resulting asset, and verify it yourself. You check the colliders, joint drives and joint limits.
- **Agentic Import:** Give an AI agent the MJCF files from Pollen Robotics' official repository and guide it through importing, configuring, and checking the robot in Isaac Sim. SimReady validation checks the result.

Both approaches produce a USD asset, but they give you different ways to work through the process.

:::{admonition} Editor's note
:class: note
Pollen Robotics provides the Microduck's MJCF file in its [official repository](https://github.com/pollen-robotics/microduck_rl). We'll use that file for the agentic import, following the practice of getting a robot's description directly from its manufacturer whenever possible. For the URDF import, we'll use a URDF we created from the Microduck so we can walk through the standard URDF workflow.
:::

:::{dropdown} Read more: what makes an asset simulation-ready
A robot that looks correct in the viewport isn't necessarily ready to simulate.

It might have missing colliders, incorrect masses, or joints that rotate around the wrong axes. These problems may not be obvious until the robot starts moving.

SimReady validation checks whether required simulation properties are present and properly defined. For example, it can check that links have mass properties and joints have drives.

However, **validation can't guarantee that the values are correct**.

Imagine a knee joint whose axis points in the wrong direction. The joint may have a valid axis, so the file passes validation. But when you move the knee, it bends sideways.

A **joint-motion test** reveals this kind of problem. By driving each joint toward its limits and watching how the robot moves, you can check whether its behavior matches the real robot.

The distinction matters: validation tells you whether the required properties are defined correctly. Testing helps you determine whether the robot actually behaves as intended.

:::

## Compare the Two Routes

```{raw} html
:file: images/04-two-routes.svg
```

% Embedded inline (raw html include) so it follows the theme's light and dark modes.

| | URDF Import | Agentic Import |
| --- | --- | --- |
| Starts from | A URDF file | Pollen Robotics' MJCF files |
| Result | Your own Microduck USD asset | Your own Microduck USD asset |
| Needs | Nothing extra | A coding agent |
| What you'll practice | Importing a URDF, configuring the asset, and checking each step yourself | Guiding an AI agent through the import and verifying its work |

**Which route should you choose?**

We recommend starting with **URDF Import**. URDF is common in robotics, and understanding how to import and configure one gives you a useful foundation for working with other robots.

Choose **Agentic Import** if you want to explore how an AI agent can help build a simulation asset from an MJCF description. You'll still need to review the agent's work and verify that the resulting robot behaves correctly.

Whichever route you choose, you'll save the finished asset to:

`~/microduck/robot-import/my_microduck.usda`

Choose a route to continue:

- [URDF Import](04a-urdf-import.md)
- [Agentic Import](04b-agentic-import.md)

## Practice

### Check Your Understanding

**Question 1.** A colleague sends you a robot USD that looks correct in the viewport and passes SimReady validation. What could still be wrong, and how would you find out?

:::{dropdown} Answer
Passing validation doesn't guarantee that the robot's physical properties are accurate.

For example, a joint axis might point in the wrong direction, or its pivot might be in the wrong place. A joint-motion test would reveal these problems when the connected link rotates incorrectly.

Joint limits could also be wrong. You can check them against the manufacturer's joint specifications or a trusted reference asset.

Similarly, a link might have an unrealistic mass even though its mass property is valid. Comparing the asset's values with the manufacturer's specifications would help identify the problem.
:::

**Question 2.** Your lab has two descriptions of the same robot: a URDF from the manufacturer and a USD from a community repository. Which would you import first, and what would you check?

:::{dropdown} Answer
We'd start with the manufacturer's URDF because it's maintained by the vendor and is likely the same description used by the robot's ROS software. Importing it also gives us a repeatable process when the description changes.

Regardless of which asset we use, we'd first compare the joint count, names, axes, and limits with the manufacturer's specifications.

Next, we'd run a joint-motion test to verify that the joints move as expected. Finally, we'd check the total mass and confirm that the appropriate links have collision geometry.
:::
