---
pager-prev: 04b1-setting-up-the-agent-and-isaac-sim
pager-next: 04b3-matching-the-visual-appearance
---

# Importing the Duck From Its MJCF

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

Before we can modify the duck, we need a USD file that the later steps can build on. The agent will create it from Pollen's MJCF. We need to catch two problems now, before they affect everything that follows: an incorrect up axis and a missing articulation root.

**Predict:** You open the imported duck and find it lying on its back. Which problem is more likely? Which problem might remain hidden until you press Play?

:::{dropdown} Answer
A duck lying on its back suggests an up-axis mismatch: one file uses Y up and the other uses Z up. A missing articulation root is harder to spot. The duck can look correct in the viewport, but when you press Play, its parts won't behave as a single articulated robot.
:::

![The Microduck imported from Pollen's MJCF stands upright on a gray floor in Isaac Sim, in the MJCF's own colors: gray shell, yellow feet, ankles and jaw, teal soles.](images/04b2-imported-duck.jpg)

## The MJCF Import

An MJCF describes more than a URDF. Along with bodies, joints and meshes, it includes actuators, sensors, materials and MuJoCo solver settings. It also defines **sites**: named locations used for things such as IMU placement.

Isaac Sim's MJCF importer (`isaacsim.asset.importer.mjcf`) turns all of that into USD. Each MJCF body becomes a rigid body prim, and each hinge joint becomes a revolute joint. They sit together in one articulation.

The 14 `<position>` actuators become joint drives. Pollen's MJCF sets them for MuJoCo, though, so the PhysX drives arrive with a force limit and no stiffness or damping. Those are the two gains that make a drive pull. Sites come in as small `Sphere` prims. Nothing in the file acts as a sensor or a camera yet.

The importer writes a layered package. A top file points to payload files for geometry, materials, instances and one physics layer per engine. We pick the physics layer with a `Physics` variant set (`mujoco`, `none`, `physics`, `physx`), and it starts unselected.

With no Physics variant selected, the duck has no rigid bodies or joints at all. The prompt therefore asks the agent to select `physx` and save one flat file.

The importer also uses mesh [instancing](https://docs.nvidia.com/learn-openusd/latest/asset-modularity-instancing/what-is-instancing.html). Instancing saves memory, but it locks the contents of each part, so we cannot edit it from the scene. We ask the agent to make the meshes directly editable, edit the duck, and turn instancing back on once the edits are done.

## Prompt the Agent

Send the following prompt to your agent. It uses the course folders and the default server port.

```text
You are working in this folder. Isaac Sim is running with its remote Python server on 127.0.0.1:8226. Isaac Sim's skills are in skills/ (index: skills/SKILLS.md). Don't start or stop Isaac Sim.

Use the MJCF file reference/microduck_rl/src/mjlab_microduck/robot/microduck/robot_walk.xml (Pollen Robotics' Microduck, a small two-legged duck robot) and Isaac Sim's MJCF importer to import the duck into USD, saved as work/microduck_01_import.usd. Requirements:
- Meters per unit 1.0 and Z up for the stage.
- One articulation for the whole duck, with a floating base (it walks; don't fix it to the world).
- Use the physx Physics variant, and save one self-contained file.
- Keep the MJCF's joint names; the duck has 14 actuated joints.
- Make the meshes directly editable, not instanced.
- Don't add anything the MJCF doesn't have (no new materials, sensors or drives).

When you finish, tell me which inputs you used, which skill and importer settings you used, which steps were blocked or skipped and why, and anything that was missing or unclear. Then list: the stage's up axis and meters per unit, the articulation root prim path, the number of rigid bodies, and the 14 joint names with their lower and upper limits in degrees.
```

You can change the wording, but keep these three requirements:

- **Floating base,** because the duck walks. You fix it to the world only on a test stage.
- **The `physx` variant, flattened,** so the file has physics and doesn't depend on the importer's payload files.
- **No instancing,** so we can edit each part.

Its report may also flag things you didn't ask about, such as the missing camera prim, the sites arriving as spheres, or a body renamed `neck_pitch_1` because a joint has the same name. If your agent reports a temporary folder it couldn't delete, delete it yourself.

## Check Before Continuing

Don't rely only on the agent's report. Verify the saved USD file with a short script.

1. In Isaac Sim, choose **File > Open** and open `work/microduck_01_import.usd`.
2. In the viewport, press **F** to frame the duck.
3. Choose **Window > Script Editor**, then **File > Open**.
4. Open `~/microduck/robot-import/scripts/04b2_check_import.py` and press **Run**. The script is shown here:

```{literalinclude} ../../course-files/robot-import/scripts/04b2_check_import.py
:language: python
:lines: 16-
```

The script prints the stage's facts. You should see this output:

```{code-block} text
:class: terminal-output

up axis: Z | meters per unit: 1.0
articulation roots: ['/microduck/Geometry/trunk_base']
fixed joints: none (floating base)
rigid bodies: 15 | total mass (kg): 0.737
revolute joints: 14
  left_ankle         -90.0    90.0 deg
  left_knee          -90.0    90.0 deg
  left_hip_pitch     -90.0    90.0 deg
  left_hip_roll      -22.0    22.0 deg
  left_hip_yaw       -25.0    30.0 deg
  head_roll          -25.0    25.0 deg
  head_yaw          -170.0   170.0 deg
  head_pitch         -90.0    90.0 deg
  neck_pitch         -90.0    60.0 deg
  right_ankle        -90.0    90.0 deg
  right_knee         -90.0    90.0 deg
  right_hip_pitch    -90.0    90.0 deg
  right_hip_roll     -22.0    22.0 deg
  right_hip_yaw      -30.0    25.0 deg
cameras on the duck: none
```

**Check:** the duck stands upright in the viewport, and your output matches the sample: one articulation root, no fixed joints, 15 rigid bodies, 14 revolute joints and no camera.

![File > Open loads work/microduck_01_import.usd, F frames the duck, and Window > Script Editor runs the check script. The log prints Z up, one articulation root, 15 rigid bodies and 14 revolute joints.](videos/04b2-open-and-check.mp4)

The Stage panel shows what the agent built. Expand **Geometry** and select `trunk_base`: it is the articulation root, and the bodies, joints and sites hang below it.

![The Stage panel expands Geometry, then trunk_base, and the Property panel shows the prim path /microduck/Geometry/trunk_base.](videos/04b2-stage-tree.mp4)

Your agent may choose slightly different prim names, but the body and joint counts and joint limits should match.

## When the Import Is Wrong

To see how the checker catches a mistake, we'll deliberately change the up axis without saving the file.

1. In the Script Editor, run this line, which changes the open stage's up axis to Y without saving:

   ```{code-block} python
   :class: copy-code

   from pxr import UsdGeom; import omni.usd; UsdGeom.SetStageUpAxis(omni.usd.get_context().get_stage(), "Y")
   ```

2. Run `04b2_check_import.py` again.

![The up-axis line is run in the Script Editor, then the check script prints up axis: Y with the bodies and joints unchanged.](videos/04b2-wrong-up-axis.mp4)

**Check:** the snippet now prints `up axis: Y`. The bodies and joints are still present, but the stage now uses the wrong up axis. That would also put gravity along the wrong axis in later tests.

If an import fails, inspect these in order:

1. The stage's up axis and meters per unit.
2. One articulation root, on the trunk.
3. The joint count and limits.

To discard the deliberate change, reopen the USD file using **File > Open** and choose not to save the current stage.

If any check fails, have the agent diagnose the difference before allowing it to edit the file:

```text
Report the up axis and meters per unit of the MJCF and of work/microduck_01_import.usd, and every prim that has an articulation root. Explain any difference from what I asked for before you change anything.
```

## Practice

### Challenge: The Seven Sites

The MJCF has seven sites: the IMUs, the head camera and the feet. Prompt the agent to tell you what each one became in `work/microduck_01_import.usd`, then check its answer against the Stage panel.

:::{dropdown} Agentically driven: prompt
```text
Explain your plan in a few lines and wait for my OK before you run anything. Then list every <site> in robot_walk.xml and what it became in work/microduck_01_import.usd: prim path and prim type. Say whether the file has any Camera prim or IMU sensor. Don't change the file.
```
:::

**Pass mark:** The agent names all seven sites, each as a `Sphere` prim with its path, and says the file has no `Camera` prim.

:::{dropdown} Answer
Expected: seven `Sphere` prims. The `imu` sits under `trunk_base`. The `head_camera`, `head_imu`, `tof` and `mouth_tip` sit under `neck/neck_pitch_1/yaw_roll_motion/jaw_soft`, and `left_foot` and `right_foot` sit under the ankles. There's no camera and no IMU sensor.

:::

### Challenge: Import a Robot of Your Choice

The duck is only one robot. Try the same route on a robot you pick yourself. If you don't know which one yet, the agent can suggest three and tell you each one's license before you commit.

:::{dropdown} Agentically driven: prompt
```text
I'm new to Isaac Sim. Suggest three small open-source robots with URDF or MJCF files, such as a robot arm, a quadruped and a wheeled robot, with the license for each. Then import the one I choose into a new stage.

Before you run anything, explain your plan and wait for me to choose. Download the robot's files into reference/, and read the license from the downloaded files. Save the import as a new file, work/my_robot_01_import.usd. Keep the robot unchanged, with its own joint names and its own scale, but make sure the saved file has its physics switched on and doesn't depend on other files. When you finish, tell me the robot's name, where the files came from, its license, and how many joints and rigid bodies it has.
```
:::

Send this from the same folder and server as the duck prompt. The agent replies with its three suggestions and its plan, then waits. Reply with the one you want.

**Pass mark:** In Isaac Sim, open `work/my_robot_01_import.usd`. The Stage panel shows the robot, and its joints sit under a `Physics` folder. The agent's reply names the license it found in the downloaded files and gives joint and rigid body counts that match the Stage panel.

:::{dropdown} Answer
If you chose the SO-101 arm, the saved file holds one robot with six revolute joints under `Physics` (`shoulder_pan`, `shoulder_lift`, `elbow_flex`, `wrist_flex`, `wrist_roll` and `gripper`), 8 rigid bodies and one articulation root on `base_link`. The importer also added a `root_joint` that fixes the base to the world, so the agent counted 8 joints in total.

The arm sags under gravity when you press Play, because its URDF sets no joint stiffness or damping.

:::

### Challenge: URDF Versus MJCF

The duck exists as an MJCF and as a URDF. Ask the agent to import the URDF too and compare it with the MJCF import. We want to know what the two formats really change.

:::{dropdown} Agentically driven: prompt
```text
work/microduck_01_import.usd is the duck imported from the MJCF. Import the URDF version too, ~/microduck/robot-import/urdf/microduck.urdf (its meshes are in the meshes folder beside it). Then compare joint count, joint limits and masses with the MJCF import. Report the differences.

Before you run anything, explain your plan and wait for me to say go. Save the URDF import as a new file, work/microduck_urdf_import.usd, and leave work/microduck_01_import.usd as it is.
```
:::

**Pass mark:** The agent reports 14 revolute joints, the same limits on every joint and a total mass of 0.737 kg for both imports. It also names the drive-gain difference: the URDF import writes stiffness and damping of 0 on its joint drives, and the MJCF import writes neither.

:::{dropdown} Answer
The structure and the numbers match. Both imports have the same 14 joints with the same names, axes and limits, 15 rigid bodies and a total mass of 0.737 kg. Each joint drive has a 0.96 force limit.

The differences are small:

- **Drive gains.** The URDF import writes stiffness 0 and damping 0 on 13 joints, and `neck_pitch` gets neither. The MJCF import writes no gains at all. Neither duck holds a pose until we set them.
- **Sites.** Only the MJCF carries sites, so only its import has the seven small `Sphere` site prims.
- **Names.** The body above `head_yaw` is `neck_pitch_1` in the MJCF import and `neck_pitch` in the URDF import. In the URDF import, a body and a joint share one name.

:::

### Check Your Understanding

An agent imports a robot arm and reports success, but the arm doesn't move when you press Play. What do you check first?

:::{dropdown} Answer
Start by checking whether the file has physics at all, meaning an articulation root, rigid bodies and joints. With the MJCF importer, the usual cause is a `Physics` variant left unselected, which leaves meshes and no physics. If the physics is there, check that the joints have drives with stiffness.
:::

## Key Takeaways

- Check an agent's import with the same checks you'd use on your own: up axis and units, one articulation root, then joint names and limits.
- An MJCF import picks its physics with a variant. Select the one for the engine you'll use before you build on the file.
