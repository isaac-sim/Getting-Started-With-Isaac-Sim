---
pager-prev: 04a1-importing-the-duck-urdf
pager-next: 05-poses-on-a-stand
---

# Drive and Test Your Duck

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

In this lesson, we finish the duck's joint drives and test every joint's range of motion. We test on a stand that holds the trunk still, so the duck can't fall over.

![A viewport render, without the Isaac Sim window, of the duck fixed on its stand on a blue grid floor during Snap to Limits: one leg swings its foot forward and out, then the other leg, then the head tips far down and comes back up.](videos/04a4-snap-to-limits.mp4)

## Check the Drives

Each joint has a position drive, as in [Simulating Physics and Time](../robot-simulation-fundamentals/02-simulating-behavior-and-time.md#actuators). **Stiffness** pushes the joint toward its target angle, and **Damping** resists its speed. A drive built from these two terms is a PD controller, for proportional and derivative. The spring is the proportional term, and the damper is the derivative term.

If you know PID controllers, there is no integral term here. PhysX solves the spring and damper together with the joint, which keeps contact-heavy simulation stable. An integral term would wind up whenever a foot is blocked. If a task needs integral action, it belongs in the outer controller.

```{figure} ../robot-simulation-fundamentals/videos/02-damping-underdamped-critical-overdamped.mp4
:alt: Three cream-and-orange Microducks stand side by side, each fixed at the body, and each tips its head forward by the same 40 degrees. The left duck is labeled Underdamped: its head swings past the target, bounces back and rings before it settles. The middle duck is labeled Critically damped: its head reaches the target quickly and stops without overshooting. The right duck is labeled Overdamped: its head creeps slowly toward the target and is still arriving when the clip ends.

Underdamped, critically damped and overdamped drives step the same head joint to the same target, with the stiffness our duck uses.

```

1. Open `~/microduck/robot-import/my_microduck.usda`.
2. In the Stage panel, expand `microduck/Physics` and select `left_knee`.
3. In the Property panel, find **Drive > Angular**.

**Check:** **Stiffness** reads `0.00968`, **Damping** reads `0.00093` and **Max Force** reads `0.96`.

The importer took these values from the URDF. They match Pollen's servo model for the XL330. The panel shows angular gains per degree, so 0.5544 N·m/rad appears as 0.009676.

## Fix the Neck

Every joint arrived with its gains except `neck_pitch`. In the URDF, a link and a joint share that name, and the importer skips that joint's drive values. We'll enter its three values by hand.

1. Select `microduck/Physics/neck_pitch`.
2. Under **Drive > Angular**, set **Stiffness** to `0.009676` and **Damping** to `0.000925`.
3. Expand **Joint (PhysX) > Advanced**.
4. Set **Armature** to `0.0018`.

**Armature** adds the inertia of the motor's spinning rotor, as seen through its gears. It steadies light joints like the neck.

## Add Joint Friction

The URDF gives each joint a friction of 0.0048. The importer stores it for Newton but not for PhysX, so we copy it to all 14 joints at once.

1. In the Stage panel, select `left_hip_yaw` under `microduck/Physics`, then Shift-click `right_ankle` to select all 14 joints.
2. Under **Joint (PhysX) > Advanced**, set **Joint Friction** to `0.0048`.

**Check:** select any single joint. Its **Joint Friction** reads `0.0048`.

3. Choose **File > Save**.

## Optional: Give Your Duck Its Colors

The importer gives us a gray duck, because the URDF has no colors. The real Microduck is cream with an orange beak and orange soles. We can add those colors now that `my_microduck.usda` has its drives, and the physics stays the same.

This section is optional. Color changes how the duck looks and nothing else. Colliders, masses, joints and drives don't use materials, so the simulation behaves the same either way. Skip it and every later step works with a gray duck. **From here on, the course images and videos show the colored duck.** If you would like a colored version of the duck, we will provide one at the end of this module.

![Two renders of the same duck from the same camera. On the left, the imported duck is all light gray. On the right, it has a cream shell and leg covers, an orange beak strip and soles, a yellow lens ring and black servos.](images/04a2-duck-colors-before-after.png)

We'll ask an agent to do this, because the edit is small and the check is the interesting part. The course provides the colors in `~/microduck/robot-import/duck_colors.usda`, a look-only file with eight materials and the bindings that attach them to the duck's meshes. The agent layers it over your duck, then proves that nothing else changed.

1. Find `~/microduck/robot-import/duck_colors.usda`, next to `my_microduck.usda`.
2. Start a coding agent such as Claude Code or Codex in that folder. Any agent that can run Python works.
3. Paste the prompt below. The agent explains its plan first. Read it, then reply `go`.

:::{dropdown} Agentically driven: prompt
```text
I'm new to Isaac Sim. This folder is ~/microduck/robot-import. my_microduck.usda is my Microduck, imported from a URDF, and it's all gray. duck_colors.usda sits beside it: a look-only overlay from the course with the Microduck's cream-and-orange materials and the bindings that attach them to the duck's meshes.

Give my duck those colors. Before you change anything, explain your plan in a few sentences and wait for me to say go.

1. Copy my_microduck.usda to my_microduck_gray.usda as a backup, then edit my_microduck.usda. Leave duck_colors.usda as it is.
2. Layer duck_colors.usda over the duck: add it as a reference on the /microduck prim, ahead of the existing reference, so its material bindings win. Don't change any geometry, transform, physics, joint, drive, mass, collider or variant.
3. Use a Python that has pxr (Isaac Sim's python.sh works). Compose my_microduck_gray.usda and my_microduck.usda and list every attribute that differs. Group the list by kind, and tell me whether any physics, physxJoint or drive attribute is on it.

Report what you changed, the comparison result, and how I can see the colors in Isaac Sim.
```
:::

**Pass mark:** The agent reports that no `physics:`, `physxJoint:` or `drive:` attribute differs. After you reopen `my_microduck.usda` in Isaac Sim, Microduck shows a cream shell, an orange beak strip and orange soles. To reopen it, choose **File > Open Recent**, or choose **File > Open** and browse to the `microduck/robot-import` folder in your home directory. Then select `microduck` in the Stage panel and press **F** over the viewport.

The edit adds one entry to the duck's reference list. To undo it, copy `my_microduck_gray.usda` over `my_microduck.usda`. Paste the prompt again to restore the colors.

## Build the Stand

Since we haven't written software to control Microduck yet, we need a way to keep it upright. Here, a fixed joint between the trunk and the world acts as a stand.

1. Choose **File > Open** and select `building-04a2-start.usda` in the `microduck/robot-import` folder in your home directory. It holds your duck on its stand: a physics scene, a ground plane and a fixed joint on `trunk_base`.

**Check:** `FixedJoint` appears under `trunk_base`. Press **Play**, and the duck holds its pose with every joint within about 6° of its target. Press **Stop**.

## Run Snap to Limits

Snap to Limits moves each joint to its lower limit, holds it, then moves to its upper limit and holds again. Each joint reports **pass** if it reached both limits, **blocked** if it stopped short and stayed still, or **fail** if it kept moving.

1. Choose **Tools > Robotics > Asset Editors > Gain Tuner**.
2. Choose `/World/Duck` in **Robot**.
3. Select the **Test Gains** tab and check that **Test Mode** reads **Snap to Limits**.
4. In the joint table, set **Sequence** to `1` on the five `left_` joints, `2` on the five `right_` joints, and `3` on the four neck and head joints.
5. Check that **Hold Duration (s)** reads `1.0` and **Tolerance (rad/m)** reads `0.01`.

![The Gain Tuner's Test Gains tab: 1, the Test Gains tab; 2, Test Mode Snap to Limits; 3, the Sequence column, 1 on left joints, 2 on right joints and 3 on neck and head; 4, Hold Duration 1.0 and Tolerance 0.01; 5, Run Test.](images/04a4-test-gains-settings.png)

**Predict:** which joints might stop before reaching their limits?

6. Press **Play**, then select **Run Test**.

![The real Isaac Sim window running Snap to Limits on the cream and orange duck on its stand: Play, then Run Test. The progress bar fills through three sequences while the left leg, right leg, then neck and head move, and the run ends on the banner ALL GAINS OK - SOME JOINTS BLOCKED above the results table.](videos/04a2-snap-to-limits-run.mp4)

**Check:** the banner reads **ALL GAINS OK - SOME JOINTS BLOCKED**. Both `hip_roll` joints, both `hip_pitch` joints and `left_ankle` are blocked, and the other nine pass.

The hips must lift a whole leg against gravity, and the left foot reaches the floor at its limit. Snap to Limits checks angles only, so also watch each link turn about the right axis in the viewport.

## Practice

### Challenge

Make the duck nod by setting **Target Position** to `20°` on both `neck_pitch` and `head_pitch`, under **Drive > Angular**. Then tune both joints until each settles within 1° of the target.

**Pass mark:** two seconds after **Play**, both joints' angles read between 19° and 21° under **Joint State > Angular > Position** in the **Property** panel.

:::{dropdown} Reference solution
With the original gains, both joints move past 20°, because the head's weight pulls in the same direction as the nod. Scale stiffness and damping by the same factor on both joints. At ×3, both settle within 1° of the target.

| Gains | Stiffness per degree | Damping per degree | `head_pitch` | `neck_pitch` |
| --- | --- | --- | --- | --- |
| Original | `0.009676` | `0.000925` | 22.8° | 22.2° |
| ×3 | `0.029028` | `0.002775` | 20.9° | 20.6° |

Reset both targets to 0° and restore the original gains before moving on.
:::

### Check Your Understanding

Suppose a teammate uses these gains on a heavier robot with identical servos. What might happen, and what should they measure first?

:::{dropdown} Answer
The heavier robot sags more at its most loaded joints, and it may hit the servo's 0.96 N·m torque limit. Past that limit, higher gains can't add torque. They should first compare target and actual angles on the most loaded joints.
:::

## Key Takeaways

- Check each joint's drive after import. A drive with zero gains applies no torque.
- Snap to Limits shows which joints a load holds back, so read blocked joints alongside gravity and contact.

## Go Further

- The Gain Tuner's **Test Gains** tab also offers **Step Function** and **Sinusoidal** tests, which plot a joint's response over time.

## Need Help?

If you missed a step, `~/microduck/robot-import/scripts/build_my_microduck.py` rebuilds your duck without the Isaac Sim window. It copies the meshes, imports the URDF, fixes the neck and friction, and writes `~/microduck/robot-import/my_microduck.usda`.

1. In a terminal, from your Isaac Sim folder, run `./python.sh ~/microduck/robot-import/scripts/build_my_microduck.py`.

**Check:** an output line starts with `RESULT` and names `my_microduck.usda`.

The script also adds a placeholder head camera and two IMUs. The camera is hidden in the viewport, so Isaac Sim doesn't draw its view frustum as a white block, but it still produces images. The script also layers `~/microduck/robot-import/duck_colors.usda` on the duck, so the rebuilt duck is cream and orange. For a ready-made stand scene, open `building-04a2-start.usda` from `~/microduck/robot-import/`.

## Troubleshooting

:::{dropdown} The duck is still gray after the agent finishes
Isaac Sim doesn't reload a stage that's already open, so reopen `my_microduck.usda` as described in the pass mark. If it's still gray, open the viewport's **Render Mode** menu and turn off **Disable Materials (White Mode)**. If both fail, ask the agent to print the `/microduck` reference list. It should start with `duck_colors.usda`.
:::

:::{dropdown} The agent says a physics attribute differs
Copy `my_microduck_gray.usda` over `my_microduck.usda` and ask the agent to try again. The color overlay should add only materials and bindings.
:::

:::{dropdown} The head hangs down after Play
`neck_pitch` still has zero gains in `my_microduck.usda`. Repeat [Fix the Neck](#fix-the-neck) on `microduck/Physics/neck_pitch`, the joint, not the body of the same name under `Geometry`. Then save and reopen the stand scene.
:::

:::{dropdown} Armature or Joint Friction is missing
Both sit under **Joint (PhysX) > Advanced**, which starts collapsed. Expand **Advanced** to show them.
:::
