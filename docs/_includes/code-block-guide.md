## How to Use Code Blocks

Read the instructions above each block. They tell you where to run a command or
paste code and which values you need to change first. The labels below show how
to use each type of block; these examples illustrate the conventions used in
each lesson.

- **Paste:** Copy the code into the file named in the instructions. For example,
  an instruction to replace `episode_length_s` in `env_cfg.py` might show:

  ```{code-block} python
  :class: copy-code

  episode_length_s = 20.0
  ```

- **Run:** Copy the command and run it in the specified terminal or directory.
  For example, this command lists task IDs and presets from a generated project:

  ```{code-block} bash
  :class: copy-code run-code

  uv run python scripts/list_envs.py --show_presets
  ```

- **Reference:** Read the example to understand the code or command syntax.
  Reference blocks have a gray background and no copy button. You do not need to
  run or paste them. For example, angle-bracket values below are placeholders:

  ```{code-block} bash
  :class: view-code

  uv run isaaclab <command> --task <task-id>
  ```

- **Output:** Compare the block with what your command produces. Output blocks
  have a gray background and no copy button. This expected output is illustrative;
  paths, timings, and checkpoint names may differ in your run:

  ```{code-block} text
  :class: terminal-output

  Training complete.
  Checkpoint saved: logs/example-run/model_100.pt
  ```

- **Optional: Run** or **Optional: Paste:** A dashed border marks a step you can
  skip and continue the lesson. The copy button remains available. For example,
  you can optionally explore the CLI from your project directory:

  ```{code-block} bash
  :class: copy-code run-code optional-dashed

  uv run isaaclab --help
  ```

You can still select text in reference examples and output blocks.
