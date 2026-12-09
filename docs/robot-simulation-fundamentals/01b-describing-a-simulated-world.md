# Describing a Simulated World

```{raw} html
:file: ../_includes/module-types/lecture.html
```

We now look inside the scene description. We'll cover how objects get shapes and positions, and how a robot's parts move.

## Scenes and Reusable Assets

A **scene** brings together the objects that make up a simulated world and describes how they're arranged.

Some objects are simple enough to create from basic shapes, like using a sphere to make a toy ball. More complex objects, such as robots, sensors, furniture, and equipment, often come from **asset libraries** like [SimReady Central](https://huggingface.co/spaces/nvidia/simready-central). An asset is a reusable description of an object that we can bring into different scenes without building it from scratch.

Scenes are organized into a **hierarchy** of parent and child objects. This hierarchy defines how objects are grouped and positioned relative to one another. When a parent moves, its children move with it, keeping their relative positions intact.

This structure makes scenes easier to build and manage. Instead of assembling every component individually, we can add a complete robot asset, with its parts and relationships already defined, and reuse it across different environments.

```{figure} images/01-playroom-wide.png
:alt: A playroom in Isaac Sim: foam mats on the floor, a small cream-and-orange duck robot near a light-blue ball, a woman standing on the mats, a lamp, table and chairs, crates and scattered toys.
:width: 100%

The playroom scene. The Microduck stands with a ball just ahead of it, and a person stands on the mats.

```

```{figure} images/01-asset-closeups.png
:alt: Three close-ups from the same scene: a gray upholstered armchair, a tan teddy bear sitting on the floor, and a light-blue ball on the foam mats.
:width: 100%

Three of the reusable assets placed in the playroom: a sofa chair, a teddy bear and a ball. Each is its own file, referenced into the scene.

```

## Geometry and Appearance

An object's **geometry** describes its shape and dimensions. A ball can be represented by a sphere. A more detailed shape, such as a robot's body shell, may use a **mesh**, a surface assembled from vertices and faces.

Each object can carry two kinds of geometry. The **visual geometry** is what the renderer draws, so it's what cameras see. The **collision geometry** is what the physics engine uses to find contacts. The two are often different shapes. Collision geometry is usually simpler, and some components have none at all.

For a basic driving test, we might give the wheels and chassis collision shapes and omit them from sensors and cable covers. This saves computation but changes what the robot can hit. A sensor mast without collision geometry can pass straight through a doorframe. Whether this is acceptable depends on what's being tested.

```{figure} images/01-sofa-colliders.png
:alt: The sofa chair twice from the same camera: on the left its visual geometry as rendered, on the right its collision geometry shown by Isaac Sim's collider display as a dense green wireframe over the chair and yellow lines along the walls.
:width: 100%

A sofa chair in the playroom. Left: visual geometry, as the renderer draws it. Right: the collision geometry the physics engine uses, drawn in green. Building colliders with convex decomposition illustrates how a collider can follow the corresponding visual geometry closely.

```

```{figure} images/02-duck-foot-colliders.png
:alt: The cream-and-orange duck twice from the same camera: plain on the left, and on the right with Isaac Sim's collider display drawing a green convex-hull wireframe around each collider. The outlined parts are the two foot soles, the shin plates and leg servos, the two thigh covers, the trunk shell, the neck column of servos and links, and the head shell. The hip servos have no outline.
:width: 100%

The Microduck with its collision geometry drawn in green. Each collider is a convex hull around one part: the soles, shin plates, leg servos, thigh covers, trunk shell, neck column and head shell. The hip joints have no colliders, so nothing is drawn around them.

```

What do those colliders buy us? The clip below drops a robot on its side from 20 cm, twice.

```{figure} videos/01-duck-drop-colliders.mp4
:alt: The same drop twice, side by side, from the same camera. In both halves the cream-and-orange duck is tipped on its side above a pale floor plate, then released. Left, labeled Soles only, the duck falls through the floor plate and keeps going, ending up below it. Right, labeled All colliders, the duck lands on the floor and rests on its side on its head shell, trunk and thigh covers with its legs in the air.

The same drop twice. Left: only the foot soles have colliders, so the duck falls through the floor. This setup is cheaper to simulate. Right: with all its colliders, it lands and rests on its head, trunk and thigh covers.

```

An asset's appearance and physical behavior are described separately. Materials define how surfaces look and interact with light; other properties determine how they behave in physical contact and how sensors perceive them.

## Poses, Frames, and Units

A simulator uses **coordinate frames** to describe where objects are and how they're oriented in 3D space. Each frame has an origin and three axes—x, y, and z—that define its orientation.


The **world frame** provides a common reference for the entire scene. Additionally, every object has its own local frame. For example, a robot has a frame attached to its body, and each sensor can have a frame that describes where it's mounted.

An object's **pose** describes the position and orientation of a coordinate frame attached to the object, relative to a reference frame:

* **Position:** the location of the object, given as coordinates (x, y, z) relative to the reference frame's origin
* **Orientation:** the direction its axes point, given as a rotation relative to the reference frame's axes

A pose is always expressed relative to a particular frame. Consider a camera mounted on a robot arm. As the arm moves, the camera moves with it. The camera's pose relative to the arm's end effector stays the same because the camera is rigidly attached to the end effector, even though its pose in the world frame changes.

````{only} html

```{raw} html
<figure>
  <iframe class="interactive-learning-diagram" src="../_static/interactive/poses-frames-3d.html" title="Poses and frames in 3D: a robot arm with a camera on its end effector, with sliders for the base, the arm pan and three joints" loading="lazy" style="display:block; width:100%; height:900px; border:0;"></iframe>
  <figcaption>We compare the camera's pose in the end-effector frame and in the world frame.</figcaption>
</figure>
```

````

Simulators use **rigid-body transforms** to describe these relationships. A transform combines translation and rotation, typically represented by a 4×4 matrix or a position and quaternion. By combining transforms, we can convert an object's pose from one coordinate frame to another. This is called a **coordinate transformation**.

Coordinate frames also follow conventions for units and axis directions. For example, a scene might use meters for distance and the Z-axis for up. Assets can have different conventions, so checking their units and axis orientations before combining them helps ensure everything appears at the correct scale and position.

## Links, Joints, and Allowed Motion

Simulators commonly represent a robot as a set of **rigid bodies**, idealized bodies whose shapes never deform. Each rigid segment of the robot is a **link**. An arm is a chain of links from the base to the gripper. A wheeled mobile robot has a chassis link and one link per wheel.

A **joint** connects two links and defines how they can move relative to each other. For a typical one-degree-of-freedom joint, the connection is fixed except for one value: an angle or a sliding distance. As that value changes, the simulator updates the child link's pose.

The joint types you will meet most often are:

- A **revolute joint** permits rotation about a single axis. Arm elbows, wrists, and wheel axles are all revolute. Most revolute joints are limited in range, while a wheel axle is **continuous** and can spin without bound.

- A **prismatic joint** permits sliding along a single axis, as in a linear actuator or the fingers of a parallel gripper.

- A **fixed joint** permits no relative motion. It rigidly attaches one link to another, for example a camera bracket that is its own link.

```{figure} videos/01-joint-types-gallery.mp4
:alt: Four looping joint demos in a two-by-two grid, each labeled. Revolute: a metal arm with a brass weight swings about a pivot on a tan post. Prismatic (linear): the top block of a two-part tan column slides up and down along a steel shaft. Spherical: a rod with a brass weight tilts and sweeps in every direction on a ball joint set in a tan box. Gear: two meshed gears on a tan post turn together.


```

A real robot typically drives a joint with a servo or motor, and a simulator represents that with a joint drive that tracks a target position or velocity. Joint limits and drive settings are part of the joint definition.

The **configuration** of a robot is the set of values that places every part: the pose of the body plus the value of each joint. A **degree of freedom (DOF)** is one independent way the configuration can change. Each revolute or prismatic joint contributes one DOF, and a fixed joint contributes none.

There may be additional DOF depending on whether your robot is fixed relative to the world frame:

- **Fixed base.** An arm bolted to a table has no free body motion, so a six-joint arm has 6 DOF.

- **Floating base.** A robot that is not bolted down has a base that can move freely, which adds 6 DOF: three for position and three for orientation. A drone is a 6-DOF floating-base robot with no joints at all.

A robot's **kinematic structure** organizes its links and joints, usually as a tree. When inspecting it, ask three questions about each joint: Which links does it connect? Where is its axis, and which way does it point? What motion is allowed, and what are its limits?

```{figure} images/01-duck-joints.png
:alt: Two views of the duck side by side. Left, the cream-and-orange duck standing on the play mats with teal joint rings at its neck, head, hips, knees and ankles, joined by thin gray lines that trace each leg and the neck. Right, a tree that alternates links and joints: World, Duck, trunk_base, left_hip_yaw, yaw2roll, left_hip_roll, hip_l, left_hip_pitch, upper_leg_left, left_knee, leg, left_ankle, ankle_left, then neck_pitch, neck, head_pitch, neck_pitch, head_yaw.
:width: 100%

The Microduck's links and joints. Left: a teal ring indicates each of the robot's 14 revolute joints, with lines tracing the chains down each leg and up the neck. Right: the same robot's joint structure as a tree, where each joint (ring icon) connects a parent link to the child link below it. With its free-moving body, the duck has 20 degrees of freedom.

```

```{figure} videos/01-duck-joints-move.mp4
:alt: Captioned Head pitch and yaw joints driven; body fixed to a stand. The cream-and-orange Microduck stands still while its head-pitch and head-yaw joints are driven: the head nods up and down and turns left and right, and the body and legs don't move.

Two of the Microduck's revolute joints at work: head pitch nods the head and head yaw turns it, while the body stays fixed to a stand.

```

## Practice

### Check Your Understanding

A robot arm with a camera on its wrist moves while its base stays still. How can you calculate the pose of the camera relative to the base link?

:::{dropdown} Answer

We compose the transforms down the chain of links. Each joint's angle gives the pose of its child link in its parent link's frame, so the joints from the base to the wrist link give the wrist link's pose in the base frame. The camera is fixed to the wrist link, so its pose in the wrist link's frame is constant.

Multiplying the two gives the camera's pose in the base frame. That pose changes as the arm moves, even though the camera's mount stays the same.

:::

### Apply What You Learned

Sketch a robot arm mounted on a table, with a camera on its wrist. Mark a world frame, a base frame, the camera frame, and each joint's rotation axis.

Name one link whose collision shape you'd leave out for a test of picking a part from a bin, and explain when that omission would matter.

:::{dropdown} {octicon}`dependabot` Agent Tutor Prompt

Copy this prompt and include your answer:

> Review my answer to this question: Sketch a robot arm mounted on a table, with a camera on its wrist. Mark a world frame, a base frame, the camera frame, and each joint's rotation axis. Name one link whose collision shape you'd leave out for a test of picking a part from a bin, and explain when that omission would matter.

>

> My answer: [paste your answer here].

>

> Check whether my frames and joint axes are consistent, whether the camera frame is attached to the link the camera is mounted on, and whether the collision shape I left out could be omitted without changing the picking test's result. Ask for missing context rather than assuming it. Identify what I explained well, point out one gap or misconception, and ask a follow-up question that helps me improve my answer. Let me revise it before supplying a complete answer.

:::

:::{dropdown} Possible Approach

Put the world frame on the floor with Z up. The base frame sits on the table where the arm is bolted, so it stays put. The camera frame belongs on the wrist link, so its pose in the wrist frame stays fixed while its pose in the world frame follows the arm. A typical six-joint arm has a base axis pointing up, then shoulder and elbow axes pointing sideways, then three wrist axes that turn the gripper.

Leaving out the base link's collision shape is a reasonable choice for a picking test, because the base is bolted down and nothing reaches it. Leaving out the upper arm's shape is riskier, because the arm may swing into the bin's wall or another fixture. The simulated arm would pass through it, and the real one would hit it.

:::

## Key Takeaways

- A pose only means something relative to a frame, and a sensor's pose follows the link it's mounted on.

- Links and joints define how a robot's parts can move. The floor holds a mobile robot up through contact with its wheels.
