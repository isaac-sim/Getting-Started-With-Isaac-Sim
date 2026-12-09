---
pager-prev: 04b-agentic-import
pager-next: 04b2-importing-the-duck-from-its-mjcf
---

# Setting Up the Agent and Isaac Sim

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

Before the agent can import the duck, it needs access to Isaac Sim and Pollen's robot files. In this lesson, we'll set up both and test the connection.

On the next page, the agent will import the duck without you having to interact with the Isaac Sim window. Instead, it will send Python code to a server running inside Isaac Sim.

**Predict:** Your agent says, "Isaac Sim is running and connected." How could you verify that yourself?

:::{dropdown} Answer
Run the skill's health check from your own terminal. It prints `Health: OK` only when the code you send successfully runs inside Isaac Sim.
:::

## How the Agent Works

An **AI agent** is a language model that can take actions, inspect the results, and decide what to do next. In this course, the agent will run shell commands, edit files on your machine, and use the results to guide its next steps. You'll review and approve commands along the way.

The agent follows instructions provided by **skills**. Each skill is a folder containing a `SKILL.md` file that explains how to perform a particular task. Isaac Sim includes several skills in its `skills/` directory, with an index in `skills/SKILLS.md`.

We'll use two of them:

- `urdf-mjcf-to-usd-conversion` handles robot imports using Isaac Sim's URDF and MJCF importers.
- `isaac-sim-remote` lets the agent send Python code to a running Isaac Sim instance.

````{only} html

```{raw} html
<figure>
  <iframe class="interactive-learning-diagram" src="../_static/interactive/building-agent-access.html" title="How the agent reaches Isaac Sim: skills and Pollen's files feed the agent, which sends Python to Isaac Sim" loading="lazy" style="display:block; width:100%; height:410px; border:0;"></iframe>
</figure>
```

````

````{only} not html

How the agent reaches Isaac Sim. Skills tell the agent how to do each task, and the Microduck source files give it the MJCF and meshes. The agent sends Python to the remote Python server in Isaac Sim at 127.0.0.1:8226 and reads the result. You approve its commands and check the result in the Isaac Sim window.

````

The agent communicates with Isaac Sim through a **remote Python server**, provided by the `isaacsim.code_editor.python_server` extension. This server executes incoming Python code inside the running Isaac Sim application, allowing the agent to modify the stage directly.

By default, the server listens on `127.0.0.1:8226`. That address is local, so only programs on your own computer can send it commands. It doesn't use authentication, so we leave it bound to your machine and don't forward the port. The extension's [documentation](https://docs.isaacsim.omniverse.nvidia.com/latest/py/source/extensions/isaacsim.code_editor.python_server/docs/index.html) lists its `host` and `require_auth` settings.

The agent can make mistakes, even when it reports that a task is complete. That's why we'll verify its work rather than relying on its status messages. Review its plan before approving commands, and inspect the results in Isaac Sim.

## Check the Skills

Isaac Sim already includes the skills we need. You'll find them in `<isaac-sim>/skills/`, where `<isaac-sim>` is your Isaac Sim installation directory.

We'll start the agent from this directory so it can find the skills and their index.

1. Open a terminal in `<isaac-sim>`.
2. Start your agent.
3. Give the agent this prompt:

   ```text
   List the Isaac Sim skills in skills/SKILLS.md. Tell me which ones apply to importing an MJCF robot description into USD, authoring joints and physics in USD, and controlling a running Isaac Sim.
   ```

**Check:** The agent should identify `urdf-mjcf-to-usd-conversion` for importing the robot and `isaac-sim-remote` for controlling Isaac Sim.

If either skill is missing from its response, start a new agent session from `<isaac-sim>` and try again.

## Get Pollen's Files

The agent needs the original robot description and meshes to import the duck. We'll keep these source files in `reference/` and use `work/` for the files the agent creates.

Pollen's repository isn't included in the course files, so we'll clone it from GitHub.

1. In `<isaac-sim>`, create two folders: `reference` and `work`.
2. Clone Pollen's repository into `reference/` and check out the commit used in this course:

   ```{code-block} bash
   :class: copy-code run-code

   git clone https://github.com/pollen-robotics/microduck_rl.git reference/microduck_rl
   git -C reference/microduck_rl checkout d424a0c
   ```

**Check:** Confirm that this file exists:

`reference/microduck_rl/src/mjlab_microduck/robot/microduck/robot_walk.xml`

There should also be an `assets/` folder alongside it containing the robot's meshes.

The repository contains several robot variants, including `robot_allcollisions.xml`, `robot_walk_backlash.xml`, and `scene*.xml`.

We'll use `robot_walk.xml` throughout this exercise because it describes the walking duck we're building.

## Start Isaac Sim

Now we'll start Isaac Sim with the remote Python server enabled. This will let the agent send commands directly to the application.

1. Give the agent this prompt:

   ```text
   Start Isaac Sim in windowed mode with the remote Python server enabled (isaacsim.code_editor.python_server). Use a new terminal for this, and tell me when it shows "app ready".
   ```

   If your agent can't open a separate terminal, ask it for the launch command.

2. Run that command yourself in another terminal.

3. Wait until the Isaac Sim window opens and its terminal reports `app ready`.

4. Open another terminal in `<isaac-sim>`.
5. Run the remote skill's health check yourself:

   ```{code-block} bash
   :class: copy-code run-code

   python3 skills/isaac-sim-remote/scripts/isaacsim_send.py --file skills/isaac-sim-remote/scripts/health_check.py
   ```

**Check:** The output should include the Isaac Sim version and end with `Health: OK`. Other details may differ depending on your machine.

```{code-block} text
:class: terminal-output

Isaac Sim version: 6.2.0
...
Health: OK
```

You can also confirm the server from the Isaac Sim window. Choose **Window > Extensions**, search for `python_server`, and select **PYTHON SERVER** (`isaacsim.code_editor.python_server`). Its toggle should read **ENABLED**, and the **Overview** tab names port 8226.

![The Extensions window in Isaac Sim 6.2 with python_server in the search box. PYTHON SERVER, isaacsim.code_editor.python_server, is switched on and shows ENABLED, and the Overview tab says to connect on port 8226.](images/04b1-python-server-extension.png)

This result confirms that Python code sent from your terminal can run inside the Isaac Sim instance you have open.

The agent uses the same connection to control Isaac Sim.

## When It Can't Connect

Let's see what happens when the connection fails.

We'll deliberately send the health check to a port where no server is listening.

1. Run the health check again, this time adding `--port 8230` to the command.

**Check:** Because nothing is listening on that port, you should see these messages:

```{code-block} text
:class: terminal-output

Error: Cannot connect to Isaac Sim at 127.0.0.1:8230
Make sure Isaac Sim is running with isaacsim.code_editor.python_server enabled.
```

If the health check fails when you use the default port, check the following:

1. **Has Isaac Sim finished starting?** Look for `app ready` in the terminal where Isaac Sim is running.
2. **Is the remote Python server enabled?** Ask the agent to show you the exact command it used to launch Isaac Sim.
3. **Is another application using port 8226?** A second Isaac Sim instance may already be using it. Close that instance, or start your current instance on a different port and tell the agent which port to use.

Once you've resolved the issue, run the health check again to confirm the connection works.

## Practice

### Challenge: Ask the Agent What It Can Do

The skills check above only listed skills. This time we also ask how the agent will reach Isaac Sim, and we make it wait for our OK. Reading its answer is the quickest way to spot a wrong port or a missing skill.

Start the agent from `<isaac-sim>`, as in the skills check above.

:::{dropdown} Agentically driven: prompt
```text
I'm new to Isaac Sim. Before you run anything, list the Isaac Sim skills you have in skills/SKILLS.md, with one line each. Then tell me how you'll reach my running Isaac Sim, including the remote server port from the skill's instructions. Only read files for now, and wait for my OK before you run any command.
```
:::

**Pass mark:** The reply lists the skills in `skills/SKILLS.md` with one line each, including `isaac-sim-remote` and `urdf-mjcf-to-usd-conversion`. It names `isaacsim.code_editor.python_server` on `127.0.0.1` and gives the same port you use with the health check (8226 unless you changed it). It has run no command that changes anything.

:::{dropdown} Answer
The skills index lists several skills. The two we need are `isaac-sim-remote`, which sends Python to the running Isaac Sim, and `urdf-mjcf-to-usd-conversion`, which imports the robot. The address comes from the `isaac-sim-remote` skill: `127.0.0.1`, port 8226 by default. If the agent names a different port, compare it with the one your health check used.
:::

### Challenge: A First Harmless Command

Now we'll let the agent send its first command to Isaac Sim, one that only reads. It's a safe way to practice approving a plan and then checking the result against the window.

Keep Isaac Sim open on its empty stage, with the remote Python server running.

:::{dropdown} Agentically driven: prompt
```text
I'm new to Isaac Sim, and it's running with the remote Python server enabled. Before you run anything, explain your plan in a few lines and wait for my OK. Without changing anything, list the prims on my current stage and the stage's up axis and units. Don't edit or save any stage.
```
:::

**Pass mark:** The agent shows its plan and waits for your OK before it sends anything. Its answer lists the prims on the stage, such as `/World` and `/Environment/defaultLight`, and reports the up axis and units. On an empty stage in Isaac Sim 6.2 that's Z up and 1.0 meters per unit. In the Stage panel, the prims under `/World` and `/Environment` match its list, and nothing in the stage has changed.

:::{dropdown} Answer
The plan comes first, and nothing runs until you say OK. The command only reads the stage, so the Stage panel looks the same afterward. If the prim list doesn't match the panel, the agent is talking to a different Isaac Sim instance. Run the health check to see which one answers.
:::

### Check Your Understanding

Your agent reports that it imported a robot, but the Isaac Sim window still shows an empty stage. What should you check first?

:::{dropdown} Answer
Start by running the health check yourself to confirm that your terminal can communicate with the Isaac Sim instance you're viewing.

If the check passes, ask the agent which file it created and open that file in Isaac Sim. The agent may have saved the imported robot to disk without opening it, or it may have opened the file in a different Isaac Sim instance.
:::

The agent can change the stage without interacting with the Isaac Sim window. How does that work, and why should you verify its results yourself?

:::{dropdown} Answer
The agent follows instructions from a skill and sends Python code to the remote Python server running inside Isaac Sim. The server executes that code, allowing the agent to modify the live stage.

You still need to verify the results because the agent can make mistakes without recognizing them. Run the health check to confirm the connection, and inspect the stage in Isaac Sim to make sure the changes are correct.
:::

## Key Takeaways

- Start the agent from the Isaac Sim installation directory so it can find the skills in `skills/`. Confirm that it recognizes both required skills before starting the import.
- Run the health check yourself. `Health: OK` confirms that Python code sent from your terminal can execute inside Isaac Sim.
- The remote Python server executes any Python code that reaches its port. Keep it bound to `127.0.0.1` and never expose the port to other machines.
- Don't rely solely on the agent's completion messages. Review its commands and verify the results in Isaac Sim.
