---
pager-prev: 04b4-configuring-the-physics
pager-next: 04b6-packaging-the-duck-as-a-simready-asset
---

# Validating and Testing Joint Motion

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

The duck now has drives, limits and colliders. We still can't say whether the file is well formed for Isaac Sim, or whether every joint moves between its limits.

Isaac Sim has a tool for each. The SimReady validator reads the file, and the Gain Tuner's Snap to Limits test moves the joints. The agent fixes what the validator finds, on a copy, and you run both tools yourself.

**Predict:** the validator passes every physics rule. Does that mean each joint reaches its limits when you press Play?

:::{dropdown} Answer
A joint can still fall short after a clean validation. The validator checks for a mass on every body, a drive on every joint and one articulation root. It reads the file but doesn't run the simulation, so a drive too weak to reach a limit still passes.
:::

## SimReady Validation

**SimReady** is a set of requirements for an OpenUSD asset, grouped into **profiles**. We'll use the **Robot Assets** profile, which has 48 rules for robots. They cover the articulation, joints, drives and masses, and how the asset is packaged.

On the duck's working file, the rules fall into three groups:

| Group | Duck's codes on `microduck_03_physics.usd` | What to do |
| --- | --- | --- |
| Fix now | `RC.008` robot type is `Default`, `RC.009` root joint, `DJ.010` robot links and joints not prepended | Have the agent fix them on a copy |
| Physics | The other `RC` and `DJ` rules, bodies, joints, drives | Already pass |
| Packaging | `RC.001` clean folder, `RC.003` naming, `RC.004` thumbnail, `RC.005` and `RC.006` physics in a separate `physics.usd` layer, `ISA.001` payloads folder | Expected for one file in a work folder. They describe how a finished asset is packaged, and say nothing about whether the duck moves |

### Run the Validator

:::{warning}
Don't press **Apply fix** on a failure. It writes to the open file, and the agent works on a copy.
:::

1. In Isaac Sim, choose **File > Open** and open `work/microduck_03_physics.usd`.
2. Choose **Window > SimReady Asset Validation**.
3. Under **Asset**, select **Use Current Stage**.

   ![Window > SimReady Asset Validation opens, then Use Current Stage is selected under Asset.](videos/04b5-open-simready-validator.mp4)

4. Under **SimReady profile**, set the profile to **Robot Assets** and leave the version at its default, **1.1.0**.
5. Select **Validate**.

   ![The profile is set to Robot Assets, version 1.1.0, and Validate runs the 48 rules.](videos/04b5-run-robot-assets-validation.mp4)

6. Turn on **Failures only** to hide what passed.

   ![Failures only is turned on and the list shrinks to the failed requirements.](videos/04b5-failures-only.mp4)

   ![The validator summary, the Failures only filter and the failed requirements, numbered 1 to 3.](images/04b5-validator-results.png)

**Check:** the summary reads **Pass 41** and **Fail 7**, all in the Fix now and Packaging groups above. You may see **Pass 40** and **Fail 8** instead, with `RC.006` on `trunk_base` as well. The MJCF importer adds a contact-report setting there. `RC.006` is a packaging rule, in the table above.

### Prompt the Agent

```text
You are working in this folder. Isaac Sim is running with its remote Python server on 127.0.0.1:8226. Isaac Sim's skills are in skills/ (index: skills/SKILLS.md). Don't start or stop Isaac Sim.

work/microduck_03_physics.usd is Pollen Robotics' Microduck with PhysX drives configured. Make a copy, work/microduck_04_validated.usd, and leave microduck_03_physics.usd unchanged.

Run Isaac Sim's SimReady Asset Validation on the copy with the Robot Assets profile (profile ID Robot-Body-Isaac) at its default version. Report each failed rule with its code, the prims it names and its message. Fix the failures that are real problems on the copy, and validate again. Set the robot type to `Humanoid`. Don't fix a failure by disabling or skipping a check; if you think a check doesn't apply, say why and leave it failing.

Report the results before and after, what you changed and why, and anything you chose without a source (mark each one).
```

The Robot schema has no biped type. Its allowed robot types are `End Effector`, `Manipulator`, `Humanoid`, `Wheeled`, `Holonomic`, `Quadruped`, `Mobile Manipulators` and `Aerial`, and `RC.008` rejects `Default`. `Humanoid` is the closest fit for a two-legged robot, so the prompt asks for it.

The agent should leave the packaging rules failing and say why. They expect a layered asset in its own folder with a thumbnail, and the duck is a single file.

### Check the Fixes

1. Open `work/microduck_04_validated.usd`.
2. In **SimReady Asset Validation**, select **Use Current Stage**, then **Validate**.

**Check:** `RC.008`, `RC.009` and `DJ.010` now pass, and every failure left is in the packaging group. If your copy sits in `work/` beside the other files, `RC.001` fails too, and that's packaging as well.

## Snap to Limits

**Snap to Limits** is a test in the **Gain Tuner**. It commands each joint to its lower limit, then to its upper limit. A joint passes when it reaches both within **Tolerance (rad/m)**.

A joint that stops short and stays still shows `blocked`. One still moving at the end shows a failure. Joints with the same **Sequence** number move together, so we give each leg its own number and the neck and head a third.

Moving legs would throw the duck around, so the base has to be fixed for this test. We'll build a separate test stage that references `microduck_04_validated.usd` and pins the trunk in the air with a fixed joint, which leaves the validated file with its floating base. The stage has no ground: on a floor, the legs would hit it and stop short of their limits.

The **tolerance** is how close a joint must get to its limit to pass. The default is 0.01 rad (about 0.6°), which is tight for the duck's soft gains. Gravity holds the hips a few hundredths of a radian short of their limits, so we'll set the tolerance to **0.06** rad (about 3.4°).

### Build the Test Stage

1. Choose **File > New**.
2. If Isaac Sim asks to save the current stage, choose **Don't Save**. The new stage has a `/World` prim, a light and no ground.
3. Choose **Create > Physics > Physics Scene**.
4. In the **Stage** panel, select **World**.
5. Choose **File > Add Reference**.
6. Type the path of your `work` folder.
7. Select `microduck_04_validated.usd` and click **Add Reference**.
8. Double-click the new prim, `microduck_04_validated`.
9. Rename it `microduck`.
10. Search the **Stage** panel for `trunk_base`.
11. Select it and choose **Create > Physics > Joint > Fixed Joint**. The joint fixes the trunk to the world where it already hangs.
12. Choose **File > Save As**.
13. Go to `work/tests`. If `work/tests` doesn't exist yet, right-click in the file list and choose **New Folder**.
14. Set the file type to `*.usda`.
15. Name the file `fixed_base.usda` and click **Save**.

```{figure} videos/04b5-build-test-stage.mp4
:alt: The Isaac Sim window, empty after File > New. Create > Physics > Physics Scene adds a PhysicsScene prim. With World selected, File > Add Reference opens a file picker, and microduck_04_validated.usd is chosen from the work folder. The new prim is renamed microduck. Searching the Stage panel for trunk_base and choosing Create > Physics > Joint > Fixed Joint adds a FixedJoint under it. File > Save As saves the stage as work/tests/fixed_base.usda, using the *.usda file type.

Steps 1 to 15 in the real Isaac Sim UI. The stage is saved as work/tests/fixed_base.usda.
```

**Check:** the **Stage** panel shows `/World/microduck` and `/World/PhysicsScene`, and no ground. When you press **Play**, the duck hangs in the air and doesn't fall.

### Run the Test

**Predict:** with the tolerance at the default 0.01 rad, which joints fail: the legs or the neck and head?

:::{dropdown} Answer
The legs, mostly the hips. They carry the leg's weight on a soft drive, so they stop a little short. The neck and head joints reach their limits within 0.01 rad.
:::

```{figure} videos/04b5-run-the-test.mp4
:alt: The Isaac Sim window with the Gain Tuner docked beside the viewport. File > Open loads the saved work/tests/fixed_base.usda and the Microduck appears with its cream and orange parts. Tools > Robotics > Asset Editors > Gain Tuner opens, the Robot is set to /World/microduck, and Play is pressed. On the Test Gains tab, Test Mode is Snap to Limits, the Sequence column is filled in, and Tolerance is 0.06. Run Test is pressed, and the left leg, right leg, then neck and head swing to both limits in real time. The run ends on a green ALL JOINTS PASSED banner above a 14-row Snap to Limits Results table.

Steps 1 to 8 in the real Isaac Sim UI, at real speed. The run ends on ALL JOINTS PASSED.
```

1. Choose **File > Open** and open `work/tests/fixed_base.usda`.
2. Choose **Tools > Robotics > Asset Editors > Gain Tuner**, and under **Robot:** choose the duck's articulation, under `/World/microduck`.
3. Press **Play**. The Gain Tuner needs a running simulation to set up the test.
4. Open the **Test Gains** tab.
5. Set **Test Mode** to **Snap to Limits**.
6. In the **Sequence** column, set the left leg's five joints to 1, the right leg's five to 2, and `neck_pitch`, `head_pitch`, `head_yaw` and `head_roll` to 3.
7. Set **Tolerance (rad/m)** to `0.06`. Leave **Hold Duration (s)** at `1.0`.
8. Press **Run Test**, and watch the legs, head and trunk in the viewport while it runs.

**Check:** after about 18 s of simulated time, the banner under **Test Information** reads **ALL JOINTS PASSED**, the **Snap to Limits Results** table lists 14 joints, and the trunk doesn't move. In the viewport, each link turns about its own joint.

```{figure} videos/04b5-run-the-test-tight-tolerance.mp4
:alt: The Gain Tuner's Test Gains tab after the first run. Tolerance is set back to 0.01 and Run Test is pressed. The duck's legs and head swing to their limits again in real time. The run ends on a red SOME JOINTS FAILED banner above the results table, where right_hip_yaw, left_hip_roll, right_hip_roll and right_hip_pitch read BLOCKED, left_hip_pitch reads FAIL, and the neck, head, knee and ankle rows read PASS.

The same test at Tolerance 0.01. The hip rows read BLOCKED or FAIL.
```

Now set **Tolerance (rad/m)** back to `0.01` and press **Run Test** again. The banner reads **SOME JOINTS FAILED**, and the failing rows are the hips, sometimes with an ankle. That's the gap your Predict answer described.

Press **Stop** when you're done.

## When a Joint Doesn't Move

To see what a stuck joint looks like, we'll plant one whose drive has no gains, the mistake the import starts with.

1. With `work/tests/fixed_base.usda` open and the simulation stopped, run this in the Script Editor. It zeroes `left_knee`'s drive gains on the test stage only:

   ```{code-block} python
   :class: copy-code

   import omni.usd
   from pxr import UsdPhysics

   stage = omni.usd.get_context().get_stage()
   knee = next(p for p in stage.Traverse() if p.GetName() == "left_knee" and p.IsA(UsdPhysics.RevoluteJoint))
   drive = UsdPhysics.DriveAPI(knee, "angular")
   drive.GetStiffnessAttr().Set(0.0)
   drive.GetDampingAttr().Set(0.0)
   ```

2. Press **Play**.
3. Run Snap to Limits as before, at Tolerance 0.06.

**Check:** the banner reads **SOME JOINTS FAILED**, and `left_knee` fails both limits however high you set the tolerance.

When a joint fails, we diagnose it in this order:

1. Read its drive: stiffness, damping, max force (`04b4_read_physics.py`).
2. Check for anything in the way: the ground, or another link with self-collision on.
3. Only then look at the tolerance. A tolerance that has to go above a few degrees hides a problem.

Press **Stop**, and reopen `work/tests/fixed_base.usda` without saving, so the planted change is gone.

## Free Standing

Snap to Limits fixes the base, so it can't tell us whether the duck can stand. With every target at 0 on a ground plane, the duck topples forward.

A walking policy holds the duck balanced with its hips, knees and ankles bent, so zero isn't a pose the duck is built to stand in.

## Your Duck

We'll save the validated duck where the rest of the course looks for it.

1. Open `work/microduck_04_validated.usd`.
2. Choose **File > Save As**.
3. Save it as `~/microduck/robot-import/my_microduck.usda`.

**Check:** reopen `my_microduck.usda`. It has 15 rigid bodies and 14 joints, and its robot type is `Humanoid`, the closest allowed type for a two-legged robot.

It has no camera or IMU prims, only the marker spheres.

## Practice

### Challenge: Hip Tolerance

The hips are the joints that need the wider tolerance. Prompt the agent to find out why on the test stage, without changing `microduck_04_validated.usd`. Ask it to report how far short of each hip limit the joint stops and what holds it there.

:::{dropdown} Agentically driven: prompt
```text
You are working in this folder. Isaac Sim is running with its remote Python server on 127.0.0.1:8226. Isaac Sim's skills are in skills/ (index: skills/SKILLS.md). Don't start or stop Isaac Sim.

I'm new to Isaac Sim. Explain your plan in a few lines and wait for my OK before you run anything.

On work/tests/fixed_base.usda, run the Gain Tuner's Snap to Limits test (sequences: left leg 1, right leg 2, neck and head 3; tolerance 0.01 rad; hold 1.0 s). For each hip joint, report how far short of each limit it stops, in radians. Explain what holds it there, using the drive values in work/microduck_04_validated.usd. Don't change that file.
```
:::

**Pass mark:** The agent reports the hip errors in radians from a run on the test stage, and the hips it names match the ones that read `BLOCKED` or `FAIL` in your own run at 0.01. It explains them as gravity on the leg against the drive's stiffness. It leaves `microduck_04_validated.usd` unchanged.

:::{dropdown} Answer
The hip roll and pitch joints stop about 0.02–0.06 rad short. Gravity on the leg loads the joint with a torque, and the drive matches it only once the joint sits that far from its target. At 0.554 N·m/rad, a 0.03 N·m load needs about 0.05 rad. Tripling the stiffness shrinks the gap, but the hips still fail at 0.01 rad. The course raises the tolerance and leaves the gains alone, since they're Pollen's fitted servo values.

:::

### Challenge: Review the Agent

An agent can explain a change it made earlier, and we can check the claim. Ask it what it changed on `head_pitch` in the physics step, then look for the same values in the Property panel. A new agent session may not remember the earlier work, so the prompt has it answer from the two files.

:::{dropdown} Agentically driven: prompt
```text
You are working in this folder. Isaac Sim is running with its remote Python server on 127.0.0.1:8226. Isaac Sim's skills are in skills/ (index: skills/SKILLS.md). Don't start or stop Isaac Sim.

I'm new to Isaac Sim. What did you change on head_pitch, and why? Point me to where I can see it in the UI.

Explain your plan in a few lines and wait for my OK before you run anything. You may not remember an earlier session, so answer from the files. Compare work/microduck_01_import.usd with work/microduck_03_physics.usd and report what differs on the head_pitch joint. Give each value with its unit. For each one, say whether the file shows why it was set, or whether you're inferring the reason. Then tell me which panel, prim and property to open in Isaac Sim to see the same values. Don't change either file.
```
:::

**Pass mark:** Open `work/microduck_03_physics.usd`, select `head_pitch` in the **Stage** panel, and find the same values in the **Property** panel. The drive's stiffness, damping and target, and the joint's maximum velocity, match the agent's reply.

:::{dropdown} Answer
The agent should list five properties added on `head_pitch`: the drive type (`force`), stiffness, damping, target position 0 and maximum joint velocity. It should mark every reason as its own inference, because the files hold values and no explanations.

The Property panel shows the stored numbers, so stiffness and damping read per degree, not per radian: 0.554 N·m/rad × π/180 is about 0.00967. The velocity reads 738 deg/s if the agent used the 6.0 V row.

:::

### Challenge: Bring Your Robot Through the Whole Route

This is the capstone for the module. Take the robot you imported in the challenge on [Importing the Duck From Its MJCF](04b2-importing-the-duck-from-its-mjcf.md), saved as `work/my_robot_01_import.usd`, through appearance, physics and validation. If you haven't done that challenge yet, do it first. Each stage works on a new copy and leaves the one before it unchanged. The prompts don't name a robot, so they work for any robot you import. Paste them in order, and read each reply before you go on.

:::{dropdown} Agentically driven: prompt for appearance
```text
You are working in this folder. Isaac Sim is running with its remote Python server on 127.0.0.1:8226. Isaac Sim's skills are in skills/ (index: skills/SKILLS.md). Don't start or stop Isaac Sim.

I'm new to Isaac Sim. work/my_robot_01_import.usd is a robot I imported from the source file under reference/. Explain your plan in a few lines and wait for my OK before you run anything.

Make a copy, work/my_robot_02_appearance.usd, and change only its appearance so it looks like the real robot as closely as you can. Leave my_robot_01_import.usd unchanged.

1. Find what the real robot looks like from its maker's own sources (website, repository, documentation). Say which source you used for each color.
2. Change materials and their bindings only. Don't change any geometry, transform, physics, joint, mass or collider.
3. Prove that nothing else changed: compare the copy with my_robot_01_import.usd and list every attribute that differs, grouped by kind.

Report each part you recolored, the color you set and its source, anything you estimated (mark each one), and the comparison result.
```
:::

:::{dropdown} Agentically driven: prompt for physics
```text
You are working in this folder. Isaac Sim is running with its remote Python server on 127.0.0.1:8226. Isaac Sim's skills are in skills/ (index: skills/SKILLS.md). Don't start or stop Isaac Sim.

I'm new to Isaac Sim. work/my_robot_02_appearance.usd is a robot I imported and recolored. Explain your plan in a few lines and wait for my OK before you run anything.

Make a copy, work/my_robot_03_physics.usd, and configure its physics for PhysX so the robot can hold a pose on its own drives. Leave my_robot_02_appearance.usd unchanged.

1. Drives: find the actuator the robot uses and its published specification (stiffness or gains, damping, maximum torque, maximum speed) in the maker's documentation or in the source file. Give every joint a position drive with those values, converted to the units Isaac Sim's drive attributes use. If a value isn't published, say so and leave it out rather than guessing.
2. Colliders: list which links have colliders and which don't. Add convex-hull colliders on the existing visual meshes only where a link has none and could touch something. Leave self-collision off. Add no mass.
3. Set each joint's drive target to 0, or to the middle of its range if 0 is outside it.

Report every value you set, its unit and where it came from; every value you estimated or assumed (mark each one); and anything you couldn't do. Then read back from the saved file one joint's drive values, its limits, and the names of the colliders that are enabled.
```
:::

:::{dropdown} Agentically driven: prompt for validation
```text
You are working in this folder. Isaac Sim is running with its remote Python server on 127.0.0.1:8226. Isaac Sim's skills are in skills/ (index: skills/SKILLS.md). Don't start or stop Isaac Sim.

I'm new to Isaac Sim. work/my_robot_03_physics.usd is a robot with drives and colliders configured. Explain your plan in a few lines and wait for my OK before you run anything.

Make a copy, work/my_robot_04_validated.usd, and leave my_robot_03_physics.usd unchanged.

1. Run Isaac Sim's SimReady Asset Validation on the copy with the Robot Assets profile (profile ID Robot-Body-Isaac) at its default version. Report each failed rule with its code, the prims it names and its message.
2. Fix the failures that are real problems on the copy, and validate again. Don't fix a failure by disabling or skipping a check. If a rule doesn't apply, say why and leave it failing. Packaging rules for a single file in a work folder are expected to fail.
3. Create a test stage, work/tests/my_robot_fixed_base.usda, that references the copy, has no ground, and fixes the robot's base to the world if the robot has a floating base. We built the duck's the same way, so the agent should too. Then list the joints Gain Tuner's Snap to Limits test needs in its Sequence column, grouped so joints that can move together share a number.

Report the results before and after, what you changed and why, and anything you chose without a source (mark each one).
```
:::

Then check the robot yourself, as we did for the duck. Open `work/my_robot_04_validated.usd` and run the validator with **Use Current Stage**. Open `work/tests/my_robot_fixed_base.usda`, press **Play**, and run **Snap to Limits** with the sequences the agent listed.

**Pass mark:** The robot passes its own validation, with every failure left in the packaging group, and Snap to Limits runs on the test stage and reports each joint. A joint that fails is a finding to trace with the steps in When a Joint Doesn't Move, not a mistake in your prompts. Every stage was saved to its own copy, `my_robot_02_appearance.usd` through `my_robot_04_validated.usd`, and `my_robot_01_import.usd` is unchanged.

:::{dropdown} Answer
Your robot's numbers will differ from the duck's, so check the structure. Each file is a new copy, and the agent's replies list each value with its source and mark every estimate. A robot with a fixed base needs no fixed joint on the test stage. A joint with no published gains stays without drive values, and the agent should say so. Validation failures about the folder, thumbnail or layers are packaging, as they were for the duck.
:::


### Check Your Understanding

Validation shows no failures outside the packaging group, and Snap to Limits reads **ALL JOINTS PASSED**. What do you now know about the duck, and what is still an assumption?

:::{dropdown} Answer
You know the physics is present and well formed, and that every joint reaches both limits under its own drive with the base fixed. You can't yet say whether the duck can stand or walk, or whether the values the agent chose match the real duck. A speed limit from a datasheet row is one of them. It stays in the agent's list of assumptions until a later test or a source settles it.
:::

An agent reports that all validation failures are fixed. What do you ask for before you believe it?

:::{dropdown} Answer
The validator's own output before and after, with rule codes, and a list of what it changed. Then run the validator yourself, since a rule that "passes" because it was skipped or disabled isn't fixed.
:::

## Key Takeaways

- Sort validator failures into fix now, physics and packaging before acting on them, and have the agent fix them on a copy.
- Test joint motion with Snap to Limits on a fixed-base test stage, and pick the tolerance from what the drives can do.
- Neither check says the duck can stand: that needs a free-standing test.
