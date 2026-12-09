---
pager-prev: 04b5-validating-and-testing-joint-motion
pager-next: 05-poses-on-a-stand
---

# Packaging the Duck as a SimReady Asset

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

The failures the validator reports say nothing about whether the duck works. Here we clear them with Isaac Sim's own tools until the Robot Assets profile reads **Pass 48, Fail 0**, then check that the packaged duck still moves.

**Predict:** the duck's physics already passes. What do you think the remaining failures ask for?

:::{dropdown} Answer
They ask for how the asset is packaged: its own folder, a root file named for the robot, physics in a separate layer, a payloads folder and a thumbnail. None of them reads a joint or a drive.
:::

## What the Robot Assets Profile Checks

A **SimReady profile** is a checklist of rules for one kind of asset. The **Robot Assets** profile has 48 rules for robots. Isaac Sim's validator groups them by what they read:

- **Structure and metadata:** the default prim, its kind, and the robot schema with its links and joints.
- **Physics setup:** rigid bodies, masses, joints, drives and one articulation root.
- **Packaging:** the folder layout, the file names, the layer that holds the physics and a thumbnail.

The profile doesn't check that the duck moves well. Joint tests do that. The profile also has no biped robot type, so the duck is marked `Humanoid`, the closest of its allowed types.

A packaged asset opens the same way in any SimReady tool, with its physics in a layer you can swap. That is why we'd bother. The [Isaac Sim asset validation page](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/robot_setup/asset_validation.html) describes the profiles.

## Run the Profile on the Validated Duck

We use `work/microduck_04_validated.usd`, the copy the agent fixed during validation. Its score depends on what your agent fixed. An example copy read **Pass 43** and **Fail 5**, because the agent had saved it in a folder of its own and fixed `DJ.010`. The copy here read **Pass 41** and **Fail 7**. The steps below end at 48 from either start.

1. Open `work/microduck_04_validated.usd`.
2. Choose **Window > SimReady Asset Validation**.
3. Select **Use Current Stage**.
4. Set the profile to **Robot Assets**.
5. Select **Validate**.
3. Turn on **Failures only**.

```{figure} videos/04b6-initial-validation.mp4
:alt: The SimReady Asset Validation window opens beside the duck. Use Current Stage is selected, the profile is set to Robot Assets, and Validate runs. The summary reads Pass 41, Fail 7. Failures only is turned on and the list shrinks to the failed requirements.

Steps 1 to 6 in the real Isaac Sim UI.
```

![The validator summary reads Pass 41, Fail 7. Under Requirement and Finding, Robot Assets Isaac shows Pass 3 and Fail 5, Drive Isaac shows Pass 2 and Fail 1, and Isaacs sition shows Fail 1.](images/04b6-validator-41-7.png)

**Check:** the summary reads about **Pass 41** and **Fail 7**. The rules are `RC.001`, `RC.003`, `RC.004`, `RC.005`, `RC.006`, `DJ.010` and `ISA.001`. All seven are about the file's layout or its metadata. You may see 40 and 8, with `RC.006` on one more prim.

## Fix It With the Asset Transformer

The **Asset Transformer** rewrites a USD file into a layered package. Its **Isaac Sim Structure** preset moves the geometry, materials and physics into separate layers under `payloads/`, and writes a small root file that opens them. Five of our failing rules pass once the layout exists.

1. Choose **Tools > Robotics > Asset Editors > Asset Transformer**.
2. Select **Pick File**.
3. Set the input to `work/microduck_04_validated.usd` and the output folder to `work/simready/microduck`.
4. Select **Load Preset > Isaac Sim Structure**.
5. Open **Profile Settings**.
6. Set the interface file to `microduck.usda`. Set it after you load the preset, because loading resets it. The file name must match the folder name, or `RC.003` keeps failing.
7. Scroll down.
8. Expand **Generate Interface**. Under **Default Variant Selections**, press **+**.
9. Enter `Physics` and `physx`.
10. Remove **Clear Default Variant Sets**.
11. Clear **Load Restructured File**.
12. Select **Execute Actions**. Answer the **Save stage?** prompt if it appears.
13. In the validator, select **Use Path**, enter `work/simready/microduck/microduck.usda`, and select **Validate**.

**Check:** the summary reads **Pass 46** and **Fail 2**. `RC.001` and `RC.004` are left.

The run leaves `transform_report.json` in the package folder, and `RC.001` objects to a stray file.

14. In the **Content** window, open `work/simready/microduck`.
15. Right-click `transform_report.json` and choose **Delete**.
16. Confirm.
17. Validate again.

**Check:** **Pass 47**, **Fail 1**. Only `RC.004` is left, the thumbnail.

The thumbnail needs an extension that is off by default, and a stage open to take it from.

18. Choose **Window > Extensions**.
19. Search for `thumbnails.usd` and turn on **Thumbnail Generator for USD**.
20. Open `work/simready/microduck/microduck.usda`.
21. Select `microduck` in the **Stage** panel and press **F** to frame it.
22. In the **Content** window, right-click `microduck.usda` and choose **Save thumbnail**.
23. Validate again.

```{figure} videos/04b6-repackage-and-fix.mp4
:alt: The Asset Transformer window opens beside the duck and the Isaac Sim Structure preset loads. The interface file is named microduck.usda, a Physics equals physx selection is added, and Execute Actions runs. Validator runs read Pass 46 Fail 2, then Pass 47 Fail 1 after transform_report.json is deleted, then Pass 48 Fail 0 after the thumbnail is saved.

Steps 1 to 28 in the real Isaac Sim UI. The validator runs after each change.
```

::::{grid} 3
:gutter: 2

:::{grid-item}
![The summary reads Pass 46, Fail 2, after the Asset Transformer.](images/04b6-validator-46-2.png)
:::
:::{grid-item}
![The summary reads Pass 47, Fail 1, after transform_report.json is deleted.](images/04b6-validator-47-1.png)
:::
:::{grid-item}
![The summary reads Pass 48, Fail 0, after the thumbnail is saved. Every requirement reads Pass.](images/04b6-validator-48-0.png)
:::
::::

**Check:** the summary reads **Pass 48** and **Fail 0**. The step that fixed each rule:

| Step | Score | Rules fixed |
| --- | --- | --- |
| Asset Transformer | 46 / 2 | `RC.003`, `RC.005`, `RC.006`, `DJ.010`, `ISA.001` |
| Delete `transform_report.json` | 47 / 1 | `RC.001` |
| Save thumbnail | 48 / 0 | `RC.004` |

The original `microduck_04_validated.usd` is unchanged. The Snap to Limits test stage still points at it.

:::{admonition} Editor's note
:class: note
The validator's **Apply fix** button on `DJ.010` fails in this build of Isaac Sim 6.2, and the score stays the same. The Asset Transformer fixes the same rule, so don't rely on **Apply fix** here.
:::

## Check That the Duck Still Moves

A clean validation doesn't show that every joint moves, so we run Snap to Limits on the packaged duck.

1. In your Isaac Sim folder, copy the test stage to `work/tests/`. It's the Snap to Limits test stage, pointed at the packaged duck.

   ```{code-block} bash
   :class: copy-code run-code

   mkdir -p work/tests && cp ~/microduck/robot-import/scripts/04b6_fixed_base_packaged.usda work/tests/fixed_base_packaged.usda
   ```
2. Open `work/tests/fixed_base_packaged.usda`.
3. Choose **Tools > Robotics > Asset Editors > Gain Tuner**.
4. Pick `/World/microduck` under **Robot:**.
5. Press **Play**.
6. Follow the steps in [Snap to Limits](04b5-validating-and-testing-joint-motion.md): **Snap to Limits**, the same sequences, **Tolerance** `0.06`, **Run Test**.

```{figure} videos/04b6-final-validation-and-snap.mp4
:alt: The validator runs on the packaged duck and reads Pass 48, Fail 0. The test stage opens, the Gain Tuner is set to Snap to Limits with sequences 1, 2 and 3 and Tolerance 0.06, and Run Test swings the legs, neck and head. The run ends on an ALL JOINTS PASSED banner above a table of 14 joints.

The final validation, then Snap to Limits on the packaged duck. Parts of the run play at higher speed.
```

**Check:** the banner reads **ALL JOINTS PASSED**, and the table lists 14 joints. The packaged duck moves as the original did.

## Package With a Script

The same steps run from a terminal. The script sets the same options and saves the thumbnail, so you don't need the extension. It reads `work/microduck_04_validated.usd` and writes `work/simready/microduck`.

```{code-block} bash
:class: copy-code run-code optional-dashed

cd ~/isaacsim
./python.sh ~/microduck/robot-import/scripts/04b6_package_duck.py
```

Open `work/simready/microduck/microduck.usda` and validate it as before.

:::{dropdown} Agentically driven: prompt
```text
You are working in this folder. Isaac Sim is running with its remote Python server on 127.0.0.1:8226. Isaac Sim's skills are in skills/ (index: skills/SKILLS.md). Don't start or stop Isaac Sim.

I'm new to Isaac Sim. work/microduck_04_validated.usd is a Microduck that passes its physics checks. Explain your plan in a few lines and wait for my OK before you run anything.

Package it as a SimReady asset in work/simready/microduck, and leave the original unchanged. Use Isaac Sim's Asset Transformer with the Isaac Sim Structure profile, name the root file microduck.usda, and set the default Physics variant to physx. Add a 256x256 thumbnail. Then run the SimReady Robot Assets validation (profile ID Robot-Body-Isaac) on microduck.usda and report each failed rule with its code. Don't disable or skip a rule.

Report the score before and after, each file you wrote, and anything you chose without a source (mark each one).
```
:::

**Pass mark:** the agent reports **Pass 48**, and its list of written files matches `work/simready/microduck`. If it stops at **Pass 47**, it skipped the thumbnail or left `transform_report.json` behind. Ask it to validate again after adding them.

## Key Takeaways

- A SimReady profile is a checklist for one kind of asset. The Robot Assets profile has 48 rules, and most of the first failures are packaging.
- The Asset Transformer, a stray-file delete and a thumbnail take the duck from 41 passes to 48.
- Validation checks the file and Snap to Limits checks the motion, so we run both on the packaged duck.

## If the Score Differs

- **Pass 47 with `RC.006` after the first validation:** the first run after Isaac Sim starts can report a physics-contact setting on the legs as a failure. Select **Validate** again.
- **Pass 47 with `RC.004`:** the thumbnail is missing. Check that `work/simready/microduck/.thumbs/256x256/microduck.usda.png` exists, and that you saved it from the packaged `microduck.usda`, not from the original.
- **Save thumbnail isn't in the menu:** turn on **Thumbnail Generator for USD** in **Window > Extensions**, then right-click the file again.
- **`RC.003` still fails:** the interface file isn't named `microduck.usda`. Run the Asset Transformer again with the name set after the preset loads.
