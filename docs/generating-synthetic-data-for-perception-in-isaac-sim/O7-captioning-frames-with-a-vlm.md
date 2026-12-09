---
pager-prev: O6-walking-people
---

# Captioning Frames With a VLM

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

We'll need a free NVIDIA account on [build.nvidia.com](https://build.nvidia.com), where we generate an API key for the hosted model that writes the captions, an internet connection, and Isaac Sim 6.2. The captioning uses free credits.

Suppose we want to find the views where a ball is half-hidden behind a toy. We'd rather not write a new annotator for one situation. The VLM Scene Captioning tool captions one camera view of the open stage at a time, so we'll try it on a handful of views. It only sees the prims that carry labels.

**Predict:** Can a vision-language model (VLM) caption frames well enough to search them?

:::{dropdown} Answer
For finding candidates, yes, but not for counting. The tool writes each caption from the labeled objects in the frame and their positions, so "a ball partly behind a toy" can come out when the labels support it. It can also miss cases or describe them wrongly, so we check every match against the box labels.
:::

## What a VLM Adds

The tool writes a short text caption for a camera view. It turns the labeled prims and their positions into a sentence, so the views become searchable by situations such as "behind" that no single label names. A caption can also be wrong, so we check a sample of them against the labels.

## Caption and Search

The tool sends the scene description to a hosted model, so it needs an NVIDIA API key. Generate one from the NIM API key page on [build.nvidia.com](https://build.nvidia.com). The scene description holds only labels and positions, not images.

In a bash terminal, save the key once to a file only you can read. The key is typed without showing on screen, and the file permissions apply only inside the parentheses:

```{code-block} bash
:class: copy-code run-code

(umask 077; read -rsp "NVIDIA API key: " k; printf '%s' "$k" > ~/.nvidia_api_key); echo
```

Each time we start Isaac Sim for this page, we load the key into the terminal first. Run these from the Isaac Sim folder:

```{code-block} bash
:class: copy-code run-code

export NVIDIA_API_KEY="$(cat ~/.nvidia_api_key)"
./isaac-sim.sh
```

The free credits are limited and their terms can change, so we'll caption only six views. That tests the idea before we think about a larger set.

1. Open **Window > Extensions**.
2. Search for `isaacsim.replicator.caption.core`.
3. Toggle it on.
4. Open **Tools > Action and Event Data Generation > VLM Scene Captioning**.
5. Open **Model Settings**, keep the default **Model URL** `https://integrate.api.nvidia.com/v1`, leave **Model Name** blank so the tool picks an available model, and click **Accept**. Results vary by model, which is why we check every match against the labels later.

   ![The VLM Scene Captioning window with Model Settings open: (1) Model URL at its default, https://integrate.api.nvidia.com/v1, and (2) Model Name (Optional) left blank, above the Accept button](images/O7-caption-window.png)

6. Open `~/microduck/synthetic-data/playroom_sdg.usda`.
7. In **Camera Prim Path**, enter the duck's head camera (`/World/Duck/Geometry/trunk_base/neck/neck_pitch/yaw_roll_motion/jaw_soft/head_camera/Camera`). To avoid typing it, select the prim in the **Stage** panel.
8. Copy its path and paste it into **Camera Prim Path**.
9. Set **Output Path** to `~/microduck/synthetic-data/captions/view01`.
10. Click **Generate Scene Graph**. The scene graph is the list of labeled prims in view and where they are, and the hosted model turns it into a caption. The caption lands in `~/microduck/synthetic-data/captions/view01/Camera/Captions/scene_graph_caption.json`.
11. Move a ball with the Move tool so a toy hides part of it, and caption again into `view02`. Repeat until we have six views, `view01` to `view06`, three with a hidden ball and three without.
12. Captions vary with the model, so adjust the words in this keyword filter to match what yours say. It finds candidates only, and the next step confirms them:

   ```{code-block} bash
   :class: copy-code run-code

   grep -il -e "behind" -e "partly hidden" -e "occlud" ~/microduck/synthetic-data/captions/*/Camera/Captions/scene_graph_caption.json
   ```

13. Open the matching views and check each one against the scene.

**Check:** You have a count of matches and how many of them were right. Count the views with a hidden ball that the search missed too.

## Practice

### Check Your Understanding

When is a caption search better than a new label, and when is it worse?

:::{dropdown} Answer
A caption search is better for finding a situation once, across many frames, without writing an annotator ("a ball behind a toy"). It's worse whenever you need every case found, or a number you'd train or score on. Captions miss cases and can be wrong, while a label is exact. The tool also writes captions from a scene graph of the labeled prims, so it can't mention anything unlabeled.
:::

## Key Takeaways

- Captions turn labels and positions into searchable text, so verify them against the labels.

```{include} ../_snippets/get-help-discord.md
```
