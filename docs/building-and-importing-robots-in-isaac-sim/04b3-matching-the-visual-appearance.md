---
pager-prev: 04b2-importing-the-duck-from-its-mjcf
pager-next: 04b4-configuring-the-physics
---

# Matching the Visual Appearance

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

Our imported duck has the colors defined in its MJCF file: a gray shell and yellow feet. The real Microduck comes in four colorways. In this lesson, we'll have the agent recreate the Cream colorway, then verify that it changed only the duck's appearance.

This step doesn't affect how the duck moves. We'll save the recolored version as `microduck_02_appearance.usd`, leaving the original import untouched. The next lesson, [Configuring the Physics](04b4-configuring-the-physics.md), starts from `microduck_01_import.usd`, so you can skip this step without affecting the rest of the course.

**Predict:** Suppose the agent accidentally changes a mass while recoloring the duck. Would you notice in the viewport?

:::{dropdown} Answer
No. Mass doesn't affect how the duck looks, and you wouldn't see its effect on motion until you press Play. To catch the mistake, you'd need to compare the two files attribute by attribute.
:::

Here's the course's reference version of the Cream colorway. The agent will aim for this appearance, although some colors may differ.

![The Microduck in the course's Cream colors, standing on a light gray floor: cream shell and leg covers, an orange beak strip and trim, a yellow lens ring, black motors, and orange soles over yellow feet.](images/04b3-cream-duck.jpg)

## Appearance

A **material** controls how a surface interacts with light. Changing a material affects how the duck appears in the viewport and through a simulated camera.

It doesn't need to affect the duck's physics. Isaac Sim separates the visible meshes from the collision geometry used to calculate contact.

For this step, we want the agent to change only material colors and bindings. Everything else, including geometry, joints, masses, and colliders, must remain identical to `microduck_01_import.usd`.

The agent doesn't have a reference photo of your particular duck, so we'll ask it to use Pollen Robotics' published colors. It must identify the source of each color and clearly label anything it estimates.

## Prompt the Agent

```text
You are working in this folder. Isaac Sim is running with its remote Python server on 127.0.0.1:8226. Isaac Sim's skills are in skills/ (index: skills/SKILLS.md). Don't start or stop Isaac Sim.

work/microduck_01_import.usd is Pollen Robotics' Microduck, imported from reference/microduck_rl/src/mjlab_microduck/robot/microduck/robot_walk.xml. Its colors don't look like the real duck. Make a copy, work/microduck_02_appearance.usd, and change only its appearance so it matches the real Microduck in the Cream colorway (shell #f7e6cb) as closely as you can. Leave microduck_01_import.usd unchanged.

1. Find what the real Microduck looks like from Pollen Robotics' own sources (their website, GitHub or Hugging Face pages). Say which source you used for each color.
2. Change materials and their bindings only. Do not change any geometry, transform, physics, joint, mass or collider.
3. Prove that nothing else changed: compare the copy with microduck_01_import.usd and list every attribute that differs, grouped by kind.

Report each part you recolored, the color you set and its source, anything you estimated (mark each one), and the comparison result.
```

The agent can confirm which attributes changed, but **it may not have rendered the result**, so it may not have checked the new colors by eye.

```{figure} images/04b3-before-after.png
:alt: Two views of the same duck from the same camera. The left file has a gray shell with yellow trim and feet, and the right file has a cream shell with orange trim and feet.
```

## Check Before Continuing

The agent says it changed only materials. Let's verify that ourselves.

![Isaac Sim with the original duck open, gray shell and yellow trim. The File menu opens, the Open File dialog takes the work folder's path, and microduck_02_appearance.usd is double-clicked. The duck reloads with a cream shell and orange trim. The camera orbits it, then Window > Script Editor opens, the comparison script is pasted and run, and the Script Editor prints the result.](videos/04b3-open-recolored.mp4)

We'll use a short script to compare the recolored duck with the original import. It compares the open file against `microduck_01_import.usd` in the same folder.

1. Choose **File > Open**.
2. Open `work/microduck_02_appearance.usd`.
3. If Isaac Sim asks whether to save the current stage, choose **Don't Save**.
4. Compare the duck in the viewport with the Cream colorway on [Pollen's Microduck page](https://pollen-robotics.com/microduck/). Look for parts whose colors don't match.
5. To read a color exactly, expand **Geometry** in the Stage panel.
6. Select a material and look at `diffuseColor` in the Property panel.

   ```{figure} images/04b3-left-shell-material.png
   :alt: The Stage panel with the duck's left_shell_material selected, and the Property panel below it showing Inputs with diffuseColor at R 0.93011, G 0.7913, B 0.5972, metallic 0.0, opacity 1.0 and roughness 0.5.
   ```

7. Choose **Window > Script Editor**, then **File > Open**.
8. Open `~/microduck/robot-import/scripts/04b3_compare_files.py` and press **Run**. The script is shown here:

```{literalinclude} ../../course-files/robot-import/scripts/04b3_compare_files.py
:language: python
:lines: 16-
```

The Script Editor prints a summary. The count of changed entries will differ if your agent recolored a different number of parts.

**Check:** The output should show `added 0, removed 0`, with every changed entry classified as a material. There should be no lines beginning with `NOT A MATERIAL`.

The number of changes will depend on how many parts your agent recolored. What matters is their type: **every change must be a material change.**

If the script reports a change to anything else, the agent modified something outside the scope of this step.

## When Something Else Changed

Let's see what happens when an unintended physics change slips into the file.

We'll deliberately change the trunk's mass, then run the comparison again. This will show us what a failed check looks like.

1. With `microduck_02_appearance.usd` open, run the following code in the Script Editor. It changes the trunk's mass to 0.3 kg and saves the file:

   ```{code-block} python
   :class: copy-code

   import omni.usd
   s = omni.usd.get_context().get_stage()
   s.GetPrimAtPath("/microduck/Geometry/trunk_base").GetAttribute("physics:mass").Set(0.3)
   s.Save()
   ```

2. Open `~/microduck/robot-import/scripts/04b3_compare_files.py` in the Script Editor again and press **Run**.

**Check:** This time, the output should include `changed physics: 1` and a line beginning with `NOT A MATERIAL`.

The viewport will look exactly the same, even though the duck's physics data has changed.

This is why visual inspection alone isn't enough. The duck can look correct while containing changes that affect its behavior.

If the agent makes an unintended change, return to `microduck_01_import.usd`. Ask it to identify the command responsible before attempting the recolor again.

For our test, you can undo the mass change by running the same code with the original mass value. The `NOT A MATERIAL` line shows that value before the arrow. Alternatively, have the agent recreate the appearance file from the original import.

## Practice

### Challenge: Restyle the Duck

Let's give the shell a team color in a new copy, compare it with the original, then delete the copy. Because the agent works on a copy, we can try any color without risking `microduck_01_import.usd`.

:::{dropdown} Agentically driven: prompt
```text
I'm new to Isaac Sim and want to try a team color on the Microduck without risking my import. Isaac Sim is running with its remote Python server on 127.0.0.1:8226. Isaac Sim's skills are in skills/ (index: skills/SKILLS.md). Don't start or stop Isaac Sim.

work/microduck_01_import.usd is my imported Microduck. Make the shell a metallic blue in a new copy of the file, work/microduck_02_team_blue.usd. Don't touch the original.

Before you run anything, explain your plan in a few sentences and wait for my OK. Then:
1. Find the material or materials that color the shell and tell me their prim paths.
2. Change those materials in the copy only.
3. Prove the original is unchanged: print the shell color and metallic value from both files side by side, and show the original's checksum before and after.

Open the copy in Isaac Sim so I can see it in the viewport. Report the materials you changed, their old and new values, and the comparison result.
```
:::

**Pass mark:** The copy shows a blue, metallic shell in the viewport. The agent's reply lists the shell materials with old and new values, and the original's checksum is the same before and after. The original still shows the gray shell when you open it. Delete `microduck_02_team_blue.usd` when you're done, so the work folder holds only files the route uses.

:::{dropdown} Answer
The shell is two parts, so expect two materials, `left_shell_material` and `right_shell_material`. Select one in the Stage panel to read its `diffuseColor` and `metallic` in the Property panel, and compare the values with the agent's list. The agent may also change `roughness` to make the blue look metallic. That's fine if it says so. A mass or joint value that differs between the files isn't, so ask the agent to explain it.
:::


### Check Your Understanding

The agent says it estimated one color because it found no source for it. Where should that show up, and how do you check it?

:::{dropdown} Answer
The agent's report should mark the color as an estimate. Then compare the part with Pollen's page, and read its `diffuseColor` in the Property panel. An unmarked estimate means the report is incomplete, so ask the agent to list every color it chose without a source.
:::

An agent accidentally changes a mass while recoloring the duck. How would you detect the mistake?

:::{dropdown} Answer
Compare the recolored file with the original import, attribute by attribute. Only material entries should differ. A mass change won't be visible in the viewport, but the comparison script flags it as `NOT A MATERIAL`.

The prompt also asks the agent to perform this comparison, giving us a result we can verify independently.
:::

You match the duck's materials to Pollen's reference photos. What changes in the simulation, and what stays the same?

:::{dropdown} Answer
The duck's appearance changes, both in the viewport and through a simulated camera. Its collision geometry, masses, joints, and drives remain unchanged, so its physical behavior stays the same.
:::

## Key Takeaways

- **Verify appearance changes.** Compare the recolored file with the original and confirm that only material entries differ.
- **Identify estimated colors.** Ask the agent to provide a source for each color and label anything it had to estimate.
