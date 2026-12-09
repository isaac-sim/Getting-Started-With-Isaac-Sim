---
pager-prev: 09-conclusion
pager-next: O2-nurec-in-a-data-run
---

# Cosmos: New Appearance From the Same Labels

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

We'd like to see the duck's walk toward the ball at dusk, in a room style we never built, without re-labeling anything. Cosmos can restyle a rendered clip, but the labels only stay useful if the objects stay where they were.

**Predict:** After Cosmos restyles the clip, do the original boxes still fit a small, fast-moving ball? The overlay you draw in a later step answers it.

We'll restyle a labeled clip with Cosmos Transfer and check which boxes survived it.

## How Cosmos Keeps the Labels

Cosmos Transfer takes a text prompt and control videos made from our clip: edges, blurred color, segmentation or depth. It generates a photorealistic video that follows them, so layout and motion stay and appearance changes. Isaac Sim's `CosmosWriter` writes those control videos from a Replicator render.

Labels from the render carry over only where objects stay put in the output. The [Cosmos3-Nano](https://huggingface.co/nvidia/Cosmos3-Nano) model page lists "disappearing or morphing objects" as a known limitation, and the fast-rolling ball is the first thing to drift.

![Six views of one head-camera frame of the playroom: the RGB render, its edges, a blurred-color copy, the semantic segmentation with the person, balls and crates in flat colors, depth with near things light, and the person and ball boxes drawn from the same render. Cosmos Transfer sees the first five; the boxes are what has to survive](images/O3-control-inputs.jpg)

We build the RGB, depth and segmentation views in the steps below. The edge panel here is a Sobel-threshold approximation of the Canny edges that Cosmos makes from the RGB video.

## Restyle a Walk

We'll render a short walk, restyle it with one control video, and then draw the original boxes on the result.

We ran the open model [Cosmos3-Nano-Sim-Transfer](https://huggingface.co/nvidia/Cosmos3-Nano-Sim-Transfer) on a rented A100 with 80 GB of memory. That is the only GPU we tried, so we can't say how much less works. The other Cosmos Transfer model, Cosmos-Transfer2.5-2B, has gated weights on Hugging Face and a hosted endpoint that needs an NVIDIA API key. We couldn't get access to either, so this page covers only the run we made.

### Render the Clip

`~/microduck/synthetic-data/scripts/cosmos_clip.py` renders 121 frames from the duck's head camera, which dollies 0.45 m toward the big blue ball while the small orange ball rolls across the floor. 121 frames is 4 seconds at 30 fps, the length the model takes in one chunk. It takes about a minute headless on an RTX 5090.

We'll read the script first, then run it.

::::{code-walk} python
:source: ../../course-files/synthetic-data/scripts/cosmos_clip.py
:label: cosmos_clip.py, lines 54–135

:::{code-step} Load the scene
:lines: 54-60
`open_stage` loads the labeled milestone in the background. We call `app.update()` until at least 60 updates have passed and no files are still loading. That way the first frame has all its textures, and the whole clip comes from one finished scene.
:::

:::{code-step} Freeze the physics
:lines: 62-66
We walk every prim and switch off rigid-body and collision physics. That keeps the clip the same on every run: nothing settles or rolls while the camera moves, and the balls sit only where the script puts them. Cosmos doesn't require this, and it works on any rendered video.
:::

:::{code-step} Copy the head camera
:lines: 68-79
We don't render through the duck's camera. Instead we define `/World/ClipCam`, copy the head camera's lens and world pose `M`, and move the copy while the duck stays put. The vertical aperture follows the 1280×720 shape, so pixels stay square. `fwd` is the look direction, flattened to the floor so the dolly runs level.
:::

:::{code-step} Pick the balls
:lines: 81-88
`Ball120` is the big blue ball and `Ball70` is the small orange one, which is inactive in the milestone, so `SetActive(True)` switches it on. Both carry the `class` label `ball`, so they share a segmentation color and each gets its own box. `put` sets a prim's translate, adding the op if it has none.
:::

:::{code-step} One render, four outputs
:lines: 91-99
A **render product** is a camera plus a resolution that Replicator renders each step. An **annotator** reads one kind of data from it: `rgb`, `distance_to_image_plane` (depth along the camera axis, in meters) and `semantic_segmentation` with `colorize=True`, which paints each class a flat color. `BasicWriter` saves `bounding_box_2d_tight` boxes from the same product. All four read one render, so the frames, depth, masks and boxes line up. `trigger=None` means it writes only when we call `schedule_write`.
:::

:::{code-step} Place the big ball and warm up
:lines: 101-113
`at` turns forward, left and height into world coordinates from the camera's starting pose. The big ball goes 1.5 m ahead and 0.35 m left, resting on the floor. Ten warm-up steps render with `delta_time=0.0`, so lighting and materials settle while simulation time stands still.
:::

:::{code-step} Dolly, roll and render
:lines: 114-121
`t` runs from 0 to 1 across the clip. Each frame moves the camera `0.45 * t` meters forward and puts the small ball on a 1.7 m path across the view. Eight subframes render the frame, `schedule_write` queues the boxes, and a second step lets the writer save them. Nothing moves between the two steps, so every output shows the same scene.
:::

:::{code-step} Save the frames
:lines: 122-135
We read each annotator and drop its alpha channel. Depth is clamped between 0.2 m and 6 m, inverted so near is light, and saved as three gray channels. RGB, depth and segmentation go to `rgb/`, `depth/` and `seg/`, and the writer fills `labels/` with the same frame numbers. Cosmos3-Nano-Sim-Transfer takes depth and segmentation as control videos and computes edges from the RGB video, so we encode those three folders next. The boxes stay behind as the labels we reuse on the restyled clip.
:::
::::

Now we run it.

1. Open a terminal in the Isaac Sim folder.
2. Run the render:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/isaacsim
   ./python.sh ~/microduck/synthetic-data/scripts/cosmos_clip.py
   ```

![A terminal runs cosmos_clip.py. Isaac Sim starts, prints a frame counter every 20 frames, and ends with "wrote 121 frames". The wait is fast-forwarded 20 times](videos/O3-render-clip.mp4)

**Check:** the output folder holds `rgb`, `depth`, `seg` and `labels`, with 121 frames in each of the first three.

### Encode the Control Videos

Cosmos makes its own edge control from the RGB video, and we send no blur control, so we skip `CosmosWriter`, the Replicator writer from the section above. [Isaac Sim 6.2: Cosmos with Replicator](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/replicator_tutorials/tutorial_replicator_cosmos.html) shows it with a different camera.

1. Go to the output folder:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/microduck/synthetic-data/datasets/cosmos_clip
   ```

2. Encode the RGB, depth and segmentation frames into three videos. The `-crf 12` setting is near lossless, so Cosmos sees clean controls:

   ```{code-block} bash
   :class: copy-code run-code

   for v in rgb depth seg; do
     ffmpeg -framerate 30 -i $v/${v}_%04d.png -c:v libx264 -crf 12 -pix_fmt yuv420p $v.mp4
   done
   ```

![The three videos from one render, side by side: the RGB clip with a yellow wall and colored floor tiles, the depth clip with near things light, and the segmentation clip with the person in pink and the balls in green. The camera moves toward the big ball and the small ball rolls across](videos/O3-control-videos.mp4)

**Check:** you have `rgb.mp4`, `depth.mp4` and `seg.mp4`, each 4 seconds long.

### Set Up Cosmos on the GPU Machine

Cosmos Transfer runs from the [cosmos-framework](https://github.com/NVIDIA/cosmos-framework) repository. We used commit `1c7676e`, Python 3.13 and the CUDA 13.0 build of PyTorch. We pin the `uv` version and the download revisions below, so your install matches ours. The model weights come from Hugging Face. They're public, but we don't rehost them, so you download them yourself.

Check the driver first with `nvidia-smi`, which prints the CUDA version it supports. On our rented machine it reported CUDA 12.7, so we also installed `cuda-compat-13-0` and put `/usr/local/cuda-13.0/compat` on `LD_LIBRARY_PATH`:

```{code-block} bash
:class: copy-code run-code

export LD_LIBRARY_PATH=/usr/local/cuda-13.0/compat
```

You won't need that on a driver that already supports CUDA 13.

1. On the GPU machine, clone the framework and check out our commit. Steps 1 to 5 all run there:

   ```{code-block} bash
   :class: copy-code run-code

   git clone https://github.com/NVIDIA/cosmos-framework ~/cosmos-framework
   cd ~/cosmos-framework && git checkout 1c7676e
   ```

2. Install it with the locked environment (also needs `ffmpeg` on the machine):

   ```{code-block} bash
   :class: copy-code run-code

   uvx --from uv==0.11.29 uv sync --locked --python 3.13 --all-extras --group cu130-train
   source .venv/bin/activate
   ```

3. Download the Sim-Transfer checkpoint:

   ```{code-block} bash
   :class: copy-code run-code

   hf download nvidia/Cosmos3-Nano-Sim-Transfer --exclude 'assets/*'
   ```

4. Download the text tokenizer:

   ```{code-block} bash
   :class: copy-code run-code

   hf download nvidia/Cosmos3-Nano --revision e59a53c25979a090fa8706c9acc0c254a6e89b92 --include 'text_tokenizer/*'
   ```

5. Download the video autoencoder:

   ```{code-block} bash
   :class: copy-code run-code

   hf download Wan-AI/Wan2.2-TI2V-5B Wan2.2_VAE.pth --revision 921dbaf3f1674a56f47e83fb80a34bac8a8f203e
   ```

6. On the workstation, copy the three control videos to the GPU machine, into `~/o3/in`. Replace `gpu-box` with your machine's ssh name:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/microduck/synthetic-data/datasets/cosmos_clip
   ssh gpu-box mkdir -p o3/in
   scp rgb.mp4 depth.mp4 seg.mp4 gpu-box:o3/in/
   ```

7. Still on the workstation, copy `cosmos_requests.py` and `cosmos_run.sh` from `~/microduck/synthetic-data/scripts/` to the GPU machine's home folder:

   ```{code-block} bash
   :class: copy-code run-code

   scp ~/microduck/synthetic-data/scripts/cosmos_requests.py ~/microduck/synthetic-data/scripts/cosmos_run.sh gpu-box:
   ```

### Restyle with One Control

We made four runs with the same settings, so they differ only in control and prompt:

- Seed 2025.
- Four sampling steps, which trade quality for speed.
- `--control-guidance 1`, which sets how strictly the output follows the control video.

The runs were edge control with a dusk prompt, depth control with the same prompt, segmentation control with the same prompt, and edge control with a midday prompt. Each takes a minute or two on a data-center GPU. Here we repeat only the first. `cosmos_requests.py` writes all four request files, with the prompts in it, and `cosmos_run.sh` runs one of them.

The dusk prompt was:

```text
A child's playroom at dusk. Low, warm lamp light and a deep blue evening glow from the window fall across a polished wooden floor with a woven rug. A person in dark jeans and gray sneakers stands still near the back wall. A large blue rubber ball sits on the floor near the person, and a small orange ball rolls across the floor in front of the camera. The camera is low to the floor and moves slowly forward. Soft shadows, realistic materials, shallow depth of field.
```

The prompt names the person, both balls and the camera motion, so Cosmos keeps the objects the labels refer to. The rug and the window are not in the render. Cosmos may paint in anything the prompt leaves open, so unconstrained prompt content becomes new scene content.

Guardrails are a safety model that screens the prompt and the generated video. The script runs with `--no-guardrails` because the guardrail model is gated. If you run it for training data, get access and leave the guardrails on.

1. On the GPU machine, write the request files:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~ && source ~/cosmos-framework/.venv/bin/activate
   python cosmos_requests.py
   ```

2. Still on the GPU machine, run the edge control with the dusk prompt:

   ```{code-block} bash
   :class: copy-code run-code

   bash cosmos_run.sh edge_dusk
   ```

3. On the workstation, copy the result back:

   ```{code-block} bash
   :class: copy-code run-code

   scp gpu-box:o3/generated/edge_dusk/edge_dusk/vision.mp4 ~/microduck/synthetic-data/restyled.mp4
   ```

![A terminal runs cosmos_run.sh edge_dusk on the A100 machine. The framework logs set-up lines and the dusk prompt, then reports the saved control video and the saved transfer outputs. A listing of the output folder shows vision.mp4. The wait is fast-forwarded 20 times](videos/O3-run-cosmos.mp4)

**Check:** `vision.mp4` is 4 seconds long. It's the restyled clip.

### Draw the Original Boxes on It

`overlay.py` (in `~/microduck/synthetic-data/scripts`) reads frames and boxes from one folder, so we split the restyled video at the render's size next to the saved boxes. The render saved boxes for the first 120 of its 121 frames, so we keep 120 frames. You can also draw the boxes with a few lines of OpenCV.

1. Make a folder with the boxes in it:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/microduck/synthetic-data
   mkdir -p datasets/cosmos_restyled
   cp datasets/cosmos_clip/labels/* datasets/cosmos_restyled/
   ```

2. Split the first 120 frames of the restyled video at 1280×720:

   ```{code-block} bash
   :class: copy-code run-code

   ffmpeg -i restyled.mp4 -vf scale=1280:720 -frames:v 120 -start_number 0 datasets/cosmos_restyled/rgb_%04d.png
   ```

3. Draw the boxes:

   ```{code-block} bash
   :class: copy-code run-code

   venv/bin/python scripts/overlay.py datasets/cosmos_restyled
   ```

![A terminal runs overlay.py on the restyled frames. It prints one line per ball box per frame with its size in pixels, fast-forwarded 12 times, and ends with "Wrote 120 overlays and contact_sheet.png"](videos/O3-overlay-script.mp4)

![The restyled dusk clip with the original boxes drawn in: the person in blue, the balls in orange, each labeled with its size. The big blue ball's box fits all the way. The small ball rolls in from the left, turns blue, and its box follows it in the frames shown](videos/O3-overlay-result.mp4)

**Check:** `datasets/cosmos_restyled/overlay/` holds one image per frame and a `contact_sheet.png`.

Here are four restyles beside the render, at frame 60.

![A grid of six views of one frame. The Isaac Sim render has a yellow wall and colored floor tiles. The four Cosmos outputs show the same person, blue ball and orange ball in a dusk room with a wooden floor (edge control), a dusk room with a window (depth control), another dusk room with a rug (segmentation control) and a bright room with pale floor tiles (edge control, midday prompt). The sixth panel is the render with the original ball boxes drawn](images/O3-cosmos-grid.jpg)

![The 4-second clip in four panels: the Isaac Sim render, the edge-control dusk restyle, the segmentation-control dusk restyle and the edge-control midday restyle. In every panel the person stands still, the big blue ball is nearly still and the small ball rolls from the left toward the person](videos/O3-cosmos-restyle.mp4)

The person and the big ball stay where they were in all four runs. The small orange ball is what moves, and it blurs and stretches as it rolls.

The small ball has a second problem: its color drifts. The same ball came back orange, red or light blue depending on the run, as the grid shows. A detector trained on these frames could pick up the color as a cue for "ball".

![Two rows of three frames from the edge-control dusk output (top) and the segmentation-control dusk output (bottom), at frames 12, 60 and 100, with the original ball boxes in green. The big blue ball's box fits in every frame. In the top row at frame 12 and in the segmentation row the boxes on the small rolling ball sit on the ball](images/O3-cosmos-overlay.jpg)

**Check:** Count the boxes that no longer fit in your overlay. Your counts will differ, because Cosmos output varies with the GPU and the software version. Expect the same pattern: the person and the big ball hold, and the rolling ball loses boxes. Example counts, for the two balls over 40 px, out of 210 boxes per run (a ball cut off by the frame edge isn't counted):

| Run | Boxes that no longer fit |
| --- | --- |
| Edge control, dusk prompt | 9 |
| Depth control, dusk prompt | 16 |
| Segmentation control, dusk prompt | 0 |
| Edge control, midday prompt | 12 |

Nearly all of the lost boxes are the rolling ball in the middle of the clip, when it moves fastest and Cosmos smears it. The 17 px marble stayed inside its box in every crop we looked at for the edge, depth and midday runs. In the segmentation run it is a faint smudge we couldn't confirm. That matches the warning above: the fast ball drifted first, and we couldn't confirm what happened to the smallest ball.

:::{dropdown} How we counted
We counted a box as lost when the ball's center or top edge sat more than a fifth of the box width from the box. We looked at a crop of every sixth frame to confirm.
:::

:::{dropdown} Answer to the Predict
Mostly yes. The big ball's box fit throughout. The rolling ball lost its box in the middle of the clip in three of the four runs in the table, and the lost boxes ranged from 9 to 16 out of 210. With segmentation control we lost none.
:::

## Practice

### Check Your Understanding

When would you trust restyled frames for training, and what would you check first?

:::{dropdown} Answer
When the overlay shows every box still on its object, which is easier for large, slow objects than for a small ball. Check the smallest and fastest objects first.
:::

## Key Takeaways

- A restyle keeps labels only where it keeps geometry, so check the boxes.
