---
pager-prev: 04-choose-your-path
pager-next: 04b1-setting-up-the-agent-and-isaac-sim
---

# Agentic Import

In this route, an AI agent turns the Microduck into a simulation-ready asset. It starts from the MJCF file, MuJoCo's robot format, in Pollen Robotics' [official repository](https://github.com/pollen-robotics/microduck_rl). The agent imports it with Isaac Sim's MJCF importer, then adds the settings the importer doesn't handle.

````{only} html

```{raw} html
<figure>
  <iframe class="interactive-learning-diagram" src="../_static/interactive/building-agentic-route.html" title="The agentic import route: select a step to open its lesson" loading="lazy" style="display:block; width:100%; height:464px; border:0;"></iframe>
</figure>
```

````

````{only} not html

The agentic import route. The Microduck's MJCF files go through four steps: Importing the Duck From Its MJCF, Matching the Visual Appearance, Configuring the Physics and Validating and Testing Joint Motion. Each step saves a new file, and the result is `my_microduck.usda`. An AI agent drives the steps by sending Python to the remote Python server in Isaac Sim at 127.0.0.1:8226. We check each result in the Isaac Sim window before the next prompt.

````

:::{note}
Agent output is not deterministic, so we must end each step with checks we run ourselves in Isaac Sim. We'll have checkpoints along the way in case your agent output isn't as expected.
:::

At the end, we save the validated duck as `~/microduck/robot-import/my_microduck.usda`.

## What You Need for This Lesson

You'll need:

- **A command-line AI agent** that supports skills and can run shell commands, such as [Claude Code](https://code.claude.com/docs/en/quickstart) or [Codex CLI](https://developers.openai.com/codex/cli). Make sure you're signed in to your model provider.
- **`git`** installed on your computer.
- **Isaac Sim's built-in agent skills.** These are included in the `skills/` folder of Isaac Sim 6.2, so there's nothing extra to install. We'll use `urdf-mjcf-to-usd-conversion` to import the robot and `isaac-sim-remote` to communicate with Isaac Sim.
- **Pollen Robotics' [`microduck_rl`](https://github.com/pollen-robotics/microduck_rl) repository**, cloned at commit `d424a0c`. This is the version our walking duck is based on. We'll clone it in [Setting Up the Agent and Isaac Sim](04b1-setting-up-the-agent-and-isaac-sim.md).
- **The [ROBOTIS XL330-M288-T e-Manual](https://emanual.robotis.com/docs/en/dxl/x/xl330-m288/)**, which we'll use to check the servo's speed.

## Pages

:::{toctree}
:maxdepth: 1
:numbered: 1

04b1-setting-up-the-agent-and-isaac-sim
04b2-importing-the-duck-from-its-mjcf
04b3-matching-the-visual-appearance
04b4-configuring-the-physics
04b5-validating-and-testing-joint-motion
04b6-packaging-the-duck-as-a-simready-asset
:::

The prompts in these lessons are adapted from the NVIDIA blog post [5 Steps to Create SimReady Assets for Robotics with Frontier AI Models](https://developer.nvidia.com/blog/5-steps-to-create-simready-assets-for-robotics-with-frontier-ai-models/).