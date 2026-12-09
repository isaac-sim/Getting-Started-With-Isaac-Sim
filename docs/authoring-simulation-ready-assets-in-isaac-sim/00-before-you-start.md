# Before You Start

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

This module builds on [Building and Importing Robots in Isaac Sim](../building-and-importing-robots-in-isaac-sim/index.md). You don't need to have done it: if you're starting here, the box below sets you up from milestone files.

## Requirements

- Isaac Sim 6.2.
- An internet connection. The milestone scenes load the floor, furniture and toys from remote servers when we open them.

```{include} ../_snippets/agent-tutor.md
```

## Get the Course Files

We get the files once, from [Get the Course Files](../index.md#get-the-course-files). The milestones, saved scenes at the start or end of a lesson, land in `~/microduck/authoring/milestones/`, and each lesson names the files it needs by their path there.

**Type full paths in Isaac Sim.** Its file pickers don't expand `~`, so give them `/home/<you>/microduck/...` where the lessons write `~/microduck/...`.

**Keep the folder structure intact.** The milestones reference the duck by a relative path, so `robot-import/` and `authoring/` must both stay under `~/microduck/`.

:::{admonition} Starting here?
:class: tip
:name: authoring-start-here

From `authoring-01b-balls-start.usda` on, the scenes need the duck from Building, `~/microduck/robot-import/my_microduck.usda`. The course files include a script that rebuilds it, so we run it once:

```{code-block} bash
:class: copy-code run-code

cd ~/isaacsim
./python.sh ~/microduck/robot-import/scripts/build_my_microduck.py
```

Then we open `~/microduck/authoring/milestones/authoring-01-start.usda` and start with Traditional Assets. Later lessons name their own milestone, so we can also start from any of them:

- `authoring-01b-start.usda` and `authoring-01b-balls-start.usda` for Testing Props.
- `authoring-02-start.usda` for Sensor Assets. It loads `duck_colors.usda`, `person_idle_pose.usda` and `toys_layout.usda`, which sit beside it.
- `authoring-04-start.usda` for Assembling the Playroom, which ends at `authoring-04-end.usda`.
:::

## One-Time Setup

We save the assets and scenes from this module under `~/microduck/authoring/`. Create the `milestones/` and `assets/` folders now, and the asset folders as we reach them:

```text
~/microduck/authoring/
├── milestones/         Starting scenes for each lesson, plus playroom.usda
└── assets/<name>/      One folder per asset, such as assets/ball/
```

## Open Your Starting Scene

We open `authoring-01-start.usda` in Isaac Sim.

**Check:** The viewport shows the playroom floor, walls and play mat. There is no duck, ball or toys yet.
