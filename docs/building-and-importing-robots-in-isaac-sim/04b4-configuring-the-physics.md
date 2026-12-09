---
pager-prev: 04b3-matching-the-visual-appearance
pager-next: 04b5-validating-and-testing-joint-motion
---

# Configuring the Physics

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

The import has rigid bodies, joints and masses. Its PhysX drives have no stiffness or damping, though, and its joints have no speed limit. Only five small parts collide, so a duck that falls over would sink through the floor.

We'll have the agent fill these in on a copy of the file. Its report should say which values it read, which it looked up, and which it chose.

**Predict:** of the drive gains, the speed limit and the colliders, which can the agent read from Pollen's files, and which must it look up or be given?

:::{dropdown} Answer
Only the colliders come from the files, because the MJCF says which geoms touch the ground. The gains and the 0.96 N·m force limit are the duck's servo values, so you give them in the prompt. Pollen's MJCF gives every actuator the same force limit. The speed limit comes from the servo's datasheet. The agent has to look it up, and it needs to pick a voltage row to do that.
:::

## What the Physics Needs

Each joint's drive works like a spring and a damper pulling the joint toward its target. The spring is the drive's **stiffness**, the pull per unit of error. The damper is its **damping**, which resists motion. Together they're the drive's **gains**.

Damping decides how a joint arrives at its target. The clip below steps a Microduck head joint to the same target with three damping values. All three use our stiffness, 0.00967 N·m per degree. We took the drive values from the specifications of the ROBOTIS XL330-M288-T servo, using Pollen's servo model below. For another robot, look in its actuator datasheet.

```{figure} ../robot-simulation-fundamentals/videos/02-damping-underdamped-critical-overdamped.mp4
:alt: Three cream-and-orange Microducks stand side by side, each fixed at the body, and each tips its head forward by the same 40 degrees. The left duck is labeled Underdamped: its head swings past the target, bounces back and rings before it settles. The middle duck is labeled Critically damped: its head reaches the target quickly and stops without overshooting. The right duck is labeled Overdamped: its head creeps slowly toward the target and is still arriving when the clip ends.

The same head joint steps to the same target with low, critical and high damping.
```

Our damping, 0.053 N·m·s/rad, is 0.000925 per degree. That is 71 % of the middle duck's, so the head joint is mildly underdamped and settles with a small overshoot.

A drive pushes back only in proportion to its error. A soft drive therefore settles short of its target, at the point where stiffness × error equals the load's torque.

Our duck uses Pollen's linearized servo, with the values in the table below. Pollen's MJCF fits the XL330, and the course's 0.554 is the same stiffness worked out from Pollen's servo model at 7.4 V.

Isaac Sim's angular drives store gains per degree. We'll find the stiffness and damping in the file multiplied by π/180.

| Setting | Course value | Pollen's MJCF | Stored in the file |
| --- | --- | --- | --- |
| Stiffness | 0.554 N·m/rad | 0.55 | 0.554 × π/180 = 0.00967 |
| Damping | 0.053 N·m·s/rad | 0.053 | 0.053 × π/180 = 0.000925 |
| Force limit | 0.96 N·m | ±0.96 | 0.96 |

The agent writes them from the prompt.

The **speed limit** comes from the servo's datasheet. The XL330-M288-T's e-Manual gives a no-load speed for each supply voltage. For our duck we use the 6.0 V row, the highest rated voltage, which works out to 738 deg/s.

| Supply | No-load speed | In deg/s |
| --- | --- | --- |
| 3.7 V | 76 rpm | 456 |
| 5.0 V | 103 rpm | 618 |
| 6.0 V | 123 rpm | 738 (the course value) |

The import has five **colliders**, the shapes PhysX uses to detect contact: `sole_left`, `sole_right`, the two `leg` colliders and `power_support`. The soles are what walking needs, and the other three are small. A duck that falls over needs shapes on its body too.

So we keep the five, and we ask the agent to add convex hulls on the trunk shell, the head shells, the thigh covers, the leg servo bodies and the neck column's servo bodies and links. They overlap nothing else, so the duck doesn't push against itself.

Anything else the agent sets should be marked as its own choice.

## Prompt the Agent

```text
You are working in this folder. Isaac Sim is running with its remote Python server on 127.0.0.1:8226. Isaac Sim's skills are in skills/ (index: skills/SKILLS.md). Don't start or stop Isaac Sim.

work/microduck_01_import.usd is Pollen Robotics' Microduck, imported from reference/microduck_rl/src/mjlab_microduck/robot/microduck/robot_walk.xml. Make a copy, work/microduck_03_physics.usd, and configure its physics for PhysX so the duck can stand on its own drives. Leave microduck_01_import.usd unchanged.

1. Drives: give all 14 joints a position drive with stiffness 0.554 N·m/rad, damping 0.053 N·m·s/rad and max force 0.96 N·m. These are Pollen's fitted values for the duck's servo. Convert to the units Isaac Sim's drive attributes use.
2. Velocity limits: give every joint a velocity limit taken from the servo's specification. The servo is a ROBOTIS Dynamixel XL330-M288-T. If you can't find a published value, say so and leave the joint without one rather than guessing.
3. Colliders: the duck must rest on its body if it falls, so give it colliders on its trunk shell, both head shells, both thigh covers, the servo bodies on the sides of both legs, both neck links, and the neck column's two servo bodies and two side plates, as convex hulls on the existing visual meshes. Keep the two soles, the two leg colliders and power_support as they are. Leave self-collision off. Add no mass to the new colliders, so the total mass stays the same. Don't delete any prim.
4. Set each joint's drive target to 0.

Report: every value you set, its unit and where it came from; every value you estimated or assumed (mark each one); and anything you couldn't do. Then list, from the saved file: one joint's stiffness, damping, max force and velocity limit as stored, and the names of the colliders still enabled.
```

```{figure} images/04b4-physics-in-property-panel.png
:alt: The Property panel for a knee joint, with outlines around its maximum joint velocity, its lower and upper limits, its drive's max force, and its damping and stiffness.
```

## Check Before Continuing

We'll read the values back with a short script that converts the stored per-degree gains back to N·m/rad.

![In Isaac Sim, File > Open opens work/microduck_03_physics.usd. Window > Script Editor opens an empty editor, which is resized, and 04b4_read_physics.py is pasted in. Pressing Run prints a table in the output pane: one row per joint with its stiffness, damping, max force and velocity limit.](videos/04b4-read-physics-check.mp4)

1. Choose **File > Open** and open `work/microduck_03_physics.usd`.
2. Choose **Window > Script Editor**, then **File > Open**.
3. Open `~/microduck/robot-import/scripts/04b4_read_physics.py` and press **Run**. The script is shown here:

```{literalinclude} ../../course-files/robot-import/scripts/04b4_read_physics.py
:language: python
:lines: 16-
```

Your output should look like this. The last line lists whichever colliders your agent left enabled:

```{code-block} text
:class: terminal-output

joint            kp N·m/rad kd N·m·s/rad maxForce vel deg/s
left_ankle            0.554        0.053     0.96     738.0
left_knee             0.554        0.053     0.96     738.0
left_hip_pitch        0.554        0.053     0.96     738.0
left_hip_roll         0.554        0.053     0.96     738.0
left_hip_yaw          0.554        0.053     0.96     738.0
head_roll             0.554        0.053     0.96     738.0
head_yaw              0.554        0.053     0.96     738.0
head_pitch            0.554        0.053     0.96     738.0
neck_pitch            0.554        0.053     0.96     738.0
right_ankle           0.554        0.053     0.96     738.0
right_knee            0.554        0.053     0.96     738.0
right_hip_pitch       0.554        0.053     0.96     738.0
right_hip_roll        0.554        0.053     0.96     738.0
right_hip_yaw         0.554        0.053     0.96     738.0
colliders enabled: sole_left, sole_right, ...
```

**Check:** all 14 rows read `0.554  0.053  0.96`, then the agent's speed limit in deg/s, and the last line lists the colliders: `sole_left` and `sole_right`, the three other original ones, and the shells and links you asked for. The course's speed limit is `738.0`. If yours differs, the next section shows how to trace and fix it.

The script lists the colliders by name. To see where they sit, open the **Eye** menu in the Viewport toolbar and choose **Show By Type > Physics > Colliders > All**. A green outline appears on every enabled collider.

![In the Viewport, the Eye menu opens and Show By Type > Physics > Colliders > All is chosen. The duck is then outlined in green: soles, legs, motors, the neck column and the head shells. The camera orbits it once.](videos/04b4-show-colliders.mp4)

Next we compare the agent's report with your output. Any value in the file that the prompt didn't give and the agent didn't read should be in its list of estimates.

## A Speed Limit From the Wrong Row

If your agent used another row, the snippet's last column won't read `738.0`. It might read `618.0`, which is valid and published but comes from the 5.0 V row. The course uses the 6.0 V row.

To diagnose any limit, work in this order:

1. Read the stored value (the snippet).
2. Find the agent's source and the row it used.
3. Compare with the datasheet row you meant, here 6.0 V.

We'll fix it with a follow-up prompt and leave the file alone ourselves, so the agent's report stays complete:

```text
Use the 6.0 V row of the XL330-M288-T e-Manual (123 rpm) for every joint's velocity limit: 738 deg/s. Update work/microduck_03_physics.usd, and read the stored value back for one joint.
```

**Check:** run `04b4_read_physics.py` again (**File > Open**, then **Run**). The last column reads `738.0` on all 14 rows.

## Practice

### Challenge: Stall Torque

The 0.96 N·m force limit is above the XL330's stall torque. Prompt it to report the e-Manual's stall torque at 5.0 V and 6.0 V and what each would do to the drive's max force, without changing the file.

:::{dropdown} Agentically driven: prompt
```text
Look up the ROBOTIS XL330-M288-T stall torque at 5.0 V and 6.0 V in the e-Manual. Compare each with the 0.96 N·m max force on the drives in work/microduck_03_physics.usd, and explain what lowering the max force to it would do when the duck holds a pose. Explain your plan and wait for my OK before you run anything. Don't change the file.
```
:::

**Pass mark:** The agent quotes 0.52 N·m at 5.0 V and 0.60 N·m at 6.0 V with its source, says that a lower max force lets gravity pull the joints further from their targets, and leaves `microduck_03_physics.usd` unchanged.

:::{dropdown} Answer
The e-Manual gives 0.52 N·m at 5.0 V and 0.60 N·m at 6.0 V. The course keeps 0.96 N·m, the force limit Pollen's MJCF gives every actuator. The duck runs its servos from a 7.4 V battery, above the e-Manual's rated range. A lower cap clips the drive torque when a joint is far from its target, so heavy links such as the head sag further.

:::

### Challenge: Break It on Purpose

We'll have the agent zero one drive in a copy, then predict what happens before pressing Play. Breaking a drive on purpose shows us what each gain does.

**Predict:** both knees are told to bend to 40°, and `left_knee` has no stiffness but keeps its damping and max force. What does the left knee do when we press Play? Does it still reach 40°, go limp, or shake?

:::{dropdown} Agentically driven: prompt
```text
You are working in this folder. Isaac Sim is running with its remote Python server on 127.0.0.1:8226. Isaac Sim's skills are in skills/ (index: skills/SKILLS.md). Don't start or stop Isaac Sim.

I'm new to Isaac Sim. work/microduck_03_physics.usd is Pollen Robotics' Microduck with its physics configured. Explain your plan first and wait for my OK before you run anything.

In a copy, set left_knee's stiffness to zero. Don't tell me what to expect.

Save the copy as work/microduck_03_knee_test.usd and leave microduck_03_physics.usd unchanged. Then write work/tests/knee_test.usda, a test stage that references the copy with the base fixed in the air (a fixed joint from trunk_base to the world at height 0.125 m, no ground, gravity 9.81 m/s2 down), and set both knee drive targets to 40 degrees on that stage only. Don't press Play. Leave the stage open in Isaac Sim, and tell me how to run it.

Report the left_knee stiffness, damping and max force as stored in the copy.
```
:::

Open `work/tests/knee_test.usda` and press Play. Then select `left_knee` and check **Joint State > Angular > Position** in the Property panel.

**Pass mark:** The agent reports the copy's `left_knee` stiffness as 0, with damping 0.000925 and max force 0.96 (the per-degree values stored in the file), and the original file is unchanged. On Play, the right knee swings to about 38° while the left knee stays near 0° and reads about -4°.

:::{dropdown} Answer
A drive pushes with a torque of stiffness × (target − angle) minus damping × speed. With stiffness at 0, the first term is gone, so nothing pulls `left_knee` toward 40°. Damping only resists motion and can't aim the joint. The knee isn't locked, so it settles at about -4°. The right knee reaches about 38°, as it does with both drives intact.

![Play on the test stage: the right knee bends toward 40° while the outlined left knee stays straight.](videos/04b4-break-it-knee.mp4)

:::

### Check Your Understanding

An agent sets a robot's joint speed limits but cites no source. What do you ask it, and what do you check yourself?

:::{dropdown} Answer
Ask for the source and the exact row or condition it used, such as the supply voltage. Then read the stored value yourself and compare it with that row of the datasheet, because a limit from the wrong row looks as plausible as a right one.
:::

After this step the agent reports that the physics is configured, and the viewport looks the same as before. Does that tell you the physics is right?

:::{dropdown} Answer
The viewport can't tell us, because gains, limits and colliders don't change how the duck looks. Read the values back and check which colliders are enabled.
:::

## Key Takeaways

- Give the agent the values you measured, and ask it to list every value it didn't read from a file or your prompt.
- For any datasheet value, check which row the agent used.
