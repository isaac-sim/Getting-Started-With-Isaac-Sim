---
pager-prev: 06-camera-and-imus
---

# Conclusion

Your Microduck now has its own scene. It stands on a support, its head camera can see a ball and a person, and its two IMUs measure its orientation relative to gravity.

![The duck, seen from behind and low down, stands in a playroom on a colored floor mat. A blue ball sits on the floor a little ahead of it, to its left, and a woman stands farther back across the room, facing the duck, with her arms at her sides.](images/07-duck-ball-person.jpg)

## What You Did

![Six stills from the module: 1, the Isaac Sim window with its Viewport, Stage and Property panels; 2, a cube resting on the ground plane; 3, your imported duck; 4, poses on a stand; 5, the head camera's view of a person and a ball; 6, the duck with the ball and the person in the playroom.](images/07-module-recap.jpg)

You started by learning the basics of Isaac Sim: navigating the Viewport, Stage, and Property panels, then giving a cube a rigid body and collider so it could fall onto the ground.

Next, you built a simulation-ready Microduck using one of two paths. In the URDF path, you imported the robot, configured its properties, and tested it. In the agentic path, you guided an AI agent through importing Pollen's MJCF, then checked and tested the result yourself.

You then fixed the duck's trunk to a stand and used the keyboard to switch between poses. This let you test its joints without needing a balance controller. Finally, you added a head camera and two IMUs, then checked their readings with a ball and a person in front of the duck.

## Module Challenge

Now bring in a robot of your own, and check that it is ready to simulate.

Choose a robot you work with or care about. Find its official URDF or MJCF description in the maker's repository. Import it with the URDF importer, or with an agent and its skills. Then verify the result. Fix the base to the world, or hang a walking robot on a stand, as you did for the duck.

If you don't have a robot in mind, pick one of these. Each comes from its maker's own repository, under an open license:

| Robot | Description | Format | License |
|---|---|---|---|
| SO-ARM101, a six-joint desktop arm | [`Simulation/SO101`](https://github.com/TheRobotStudio/SO-ARM100/tree/main/Simulation/SO101) in TheRobotStudio's SO-ARM100 repository | URDF and MJCF | Apache-2.0 |
| Unitree G1, a 29-joint humanoid | [`robots/g1_description`](https://github.com/unitreerobotics/unitree_ros/tree/master/robots/g1_description) in Unitree's unitree_ros repository, file `g1_29dof.urdf` | URDF | BSD-3-Clause |
| Unitree Go2, a 12-joint quadruped | [`unitree_robots/go2`](https://github.com/unitreerobotics/unitree_mujoco/tree/main/unitree_robots/go2) in Unitree's unitree_mujoco repository, file `go2.xml` | MJCF | BSD-3-Clause |

Clone the repository and import from where it lands. Check the license before you share anything built from it.

**What a good import shows:**

- **Joints:** The imported joint count, names, axes and limits match the source file.
- **Mass:** The total mass matches the sum of the source file's link masses, and the maker's published weight if it lists one.
- **Colliders:** Every link that can touch something has a collider. Marker links, such as a tool frame, have none.
- **Base:** The base is fixed to the world, or the robot hangs on a stand, and nothing falls when you press **Play**.
- **Motion:** After you drive every joint to a target, each one lands within a few degrees of it.

For extra credit, add a camera or an IMU on a link, then check its output.

Two scripts help. [`07_check_my_robot.py`](../../course-files/robot-import/scripts/07_check_my_robot.py) prints the first four items for the open stage. It can also compare the joints with a URDF. [`07_test_joints.py`](../../course-files/robot-import/scripts/07_test_joints.py) runs the motion test. Edit the joint names in its `TARGETS` for your robot.

:::{dropdown} Worked example: SO-ARM101
1. Get the files without copying them into the course folder:

   ```bash
   git clone --depth 1 --filter=blob:none --sparse https://github.com/TheRobotStudio/SO-ARM100 ~/so-arm100
   cd ~/so-arm100 && git sparse-checkout set Simulation/SO101
   ```

2. Choose **File > Import**.
3. Select `~/so-arm100/Simulation/SO101/so101_new_calib.urdf`. Type the full path, because the file picker doesn't expand `~`.
4. Set **USD Output** to a new folder such as `~/so101`.
5. Leave **Collision From Visuals** and **Allow Self-Collision** off.
6. Set **Base Type** to **Fixed**.
7. Select **Import**.
8. Select `so101_new_calib` in the Stage panel.
9. Set **Variants > Physics** to `physx`.
10. Add a physics scene with **Create > Physics > Physics Scene**.
11. In `~/microduck/robot-import/scripts/07_check_my_robot.py`, set `SOURCE_URDF` to the path of `so101_new_calib.urdf` and `DRIVE` to `(17.8, 0.6, 3.35)`. Open the script in the Script Editor (**File > Open**) and click **Run**. The URDF importer leaves every drive at stiffness 0, so `DRIVE` uses the servo row from the repository's `joints_properties.xml`.
12. Read the output. You should see:
   - Six joints, all on axis Z, and `names match: True` with every joint reading `match`. The limits run from ±110° on `shoulder_pan` to −10° to 100° on `gripper`.
   - Eight rigid bodies with a total mass of 0.632 kg. The source file's link masses add up to the same 0.632 kg.
   - Seventeen colliders on seven links. Only `gripper_frame_link` has none, because it's a marker.
   - A fixed joint `root_joint` from the world to `base_link`, and the articulation root on `base_link`.
13. Press **Play**. The arm holds still.
14. Open `~/microduck/robot-import/scripts/07_test_joints.py` in the Script Editor and click **Run**. Its `TARGETS` already use the SO-ARM101's joint names. Expect a largest error of about 1.4°, at `elbow_flex`. `elbow_flex` and `shoulder_lift` sag a little under the arm's weight, and the other four joints land within 0.3°.
15. Optional: add an IMU under `gripper_link` and press **Play**. At rest its three axes together read 9.81 m/s².

The other two robots follow the same steps. The G1 URDF imports 29 joints with a total mass of 35.1 kg. Unitree lists about 35 kg. The Go2 MJCF imports 12 joints with a total mass of 15.2 kg, and Unitree lists about 15 kg. Both import with their floating base replaced by a fixed joint, so hang them above the floor when you press **Play**.
:::

## Share Your Work

Share a screenshot or short clip of your robot in Isaac Sim, with its base fixed or on its stand. Include the output of `07_check_my_robot.py` and `07_test_joints.py` alongside it. Post it in the [NVIDIA Omniverse Discord](https://discord.com/invite/nvidiaomniverse) to get feedback from other learners.

## Ask Your Agent for a Review

If you'd like a second opinion first, ask your agent to compare your import with the source description. Paste this, and fill in the two paths:

```text
You are working in this folder. Isaac Sim is running with its remote Python server on 127.0.0.1:8226. Isaac Sim's skills are in skills/ (index: skills/SKILLS.md). Don't start or stop Isaac Sim, and don't change any file.

I imported a robot from its maker's description. The source file is <path to the URDF or MJCF>. My import is <path to the USD>. Compare the two and report:

1. Joint count, names, axes and limits: list every difference.
2. Total mass, and each link's mass against the source.
3. Which links have colliders and which don't.
4. What holds the base: a fixed joint to the world, or nothing.
5. Anything you couldn't check, and anything you assumed.

Say which values came from the source file and which you inferred.
```

## Key Takeaways

- **A robot is more than its 3D mesh.** In Isaac Sim, OpenUSD prims describe its appearance, collision shapes, mass, joints, and drives. The cube exercise introduced the physics properties you later checked on the duck.
- **Always verify imported assets.** Whether you use an importer or an AI agent, the source files may leave out important properties. Compare the result with a reference, test joint movement, and document any assumed values.
- **Use a stand before testing balance.** A stand lets you check a legged robot's joints and poses before its balance controller is ready.
- **Verify each sensor from its output.** Attach the sensor to the link it should measure, then inspect the camera image or IMU readings to confirm it works.

:::{card}
You've completed *Building and Importing Robots in Isaac Sim*. In the next module, [Authoring Simulation-Ready Assets in Isaac Sim](../authoring-simulation-ready-assets-in-isaac-sim/index.md), you'll build the playroom around your duck, add the ball's physics, and configure the head camera to its specification.
:::

```{include} ../_snippets/get-help-discord.md
```
