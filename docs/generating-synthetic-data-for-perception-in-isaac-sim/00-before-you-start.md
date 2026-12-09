# Before You Start

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

This module builds on [Software-in-the-Loop Testing in Isaac Sim](../software-in-the-loop-testing-in-isaac-sim/index.md), which builds on authoring and building. You don't need to have done any of them: if you're starting here, the box below sets you up from milestone files.

## Requirements

- Isaac Sim 6.2.
- ROS 2 Jazzy, for *From Detections to the Ball Game* only. It runs in the Isaac ROS environment, which [One-Time Setup](#start-the-isaac-ros-environment) sets up. If we did the SIL module, we already have it.

```{include} ../_snippets/agent-tutor.md
```

No prior machine-learning experience is required. Key concepts and terminology are explained as they are introduced.

## Get the Course Files

We get the files once, from [Get the Course Files](../index.md#get-the-course-files). The five detector files are about 400 MB in total. This module works in `~/microduck/synthetic-data/`, and its last lesson also uses `~/microduck/ros2_ws/`.

:::{admonition} Starting here?
:class: tip
:name: sdg-start-here

The module needs the duck with its head camera and the playroom. The playroom scene loads the duck from `robot-import/my_microduck.usda`, so we build that first.

1. Rebuild the duck, once:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/isaacsim
   ./python.sh ~/microduck/robot-import/scripts/build_my_microduck.py
   ```

   The head camera is part of that duck, at `/World/Duck/Geometry/trunk_base/neck/neck_pitch/yaw_roll_motion/jaw_soft/head_camera/Camera`. It stands in for Pollen's camera module, with a resolution of 1280×720 and a 62° horizontal field of view.
2. Open `~/microduck/synthetic-data/milestones/sdg-00-start.usda`. It holds the playroom, with the duck at `/World/Duck`, balls labeled `class: ball`, a person labeled `class: person` and toys labeled `class: toy`.
3. For *From Detections to the Ball Game* only, we need the ball game and its launch file. They are in `~/microduck/ros2_ws/src/duck_demo/`, and [One-Time Setup](#one-time-setup) builds them.

Later lessons have their own scenes: `sdg-02-end.usda`, `sdg-06-end.usda`, `sdg-07-perception-start.usda` and `sdg-07-game-start.usda`. All sit in `~/microduck/synthetic-data/milestones/`.
:::

## One-Time Setup

### Start the Isaac ROS Environment

1. Install Isaac ROS with [Isaac ROS Getting Started](https://nvidia-isaac-ros.github.io/v/release-4.6/getting_started/index.html).

2. Point a terminal at the workspace:

   ```{code-block} bash
   :class: copy-code run-code

   export ISAAC_ROS_WS=~/workspaces/isaac_ros-dev
   ```

3. Enter the container:

   ```{code-block} bash
   :class: copy-code run-code

   isaac-ros activate
   ```

4. If it doesn't start, run `sudo isaac-ros init docker` once and try again.

5. Inside the container, install the detection messages:

   ```{code-block} bash
   :class: copy-code run-code

   sudo apt-get install -y ros-jazzy-vision-msgs
   ```

**Check:** inside the container, `ros2 pkg prefix vision_msgs` prints `/opt/ros/jazzy`.

### Check the Model Files

The pack includes the detector files we use in this module, in ONNX format, a portable model file format, along with the three evaluation datasets. We render the walking-camera set later, in *From Detections to the Ball Game*.

#### Verify the checksums

We check each file against its full SHA-256. Each line prints `OK` when the file matches:

```{code-block} bash
:class: copy-code run-code

cd ~/microduck/synthetic-data/models
sha256sum -c <<'EOF'
7d2c83e475a2019a91f97faf9902d1b3326f85d74612365ec61c75dcf9858681  duck_ball_person.onnx
0518af1680762ebb3d6000780c4f47f97b0c9994b951e96e5b62456f3a85cd3a  duck_ball_person_randomized_lighting.onnx
e8c6346ba7f9c7940753f68086b7cd1c51e4053cd8246e5d642ad63449c5fc09  duck_ball_person_fixed_lighting.onnx
d1fb77b765a663903cce406ec1fc59585e479bc2425adb4e97fdc5cada355565  duck_ball_person_matched_grain.onnx
4978351d3272cd85e1ff9efc65aadd2f0e3f409e24092f37db12ae230213e62a  duck_ball_person_random_grain.onnx
EOF
```

If a file is only a few hundred bytes, it's a Git LFS pointer. Run `git lfs pull` in your clone, run the `cp -rT` command from [Get the Course Files](../index.md#get-the-course-files) again and repeat the check.

#### Export the COCO detector

This needs [uv](https://docs.astral.sh/uv/).

```{code-block} bash
:class: copy-code run-code

cd ~/microduck/synthetic-data
uv run -q --python 3.12 \
  --with torch \
  --with transformers \
  --with onnx \
  --with onnxruntime \
  --with numpy \
  --with pillow \
  python scripts/export_coco_detector.py models/rtdetr_v2_r18_coco.onnx
```

**Check:** `ls -l models/rtdetr_v2_r18_coco.onnx` shows about 81 MB.

#### Set up the scoring environment

1. Create the environment:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/microduck/synthetic-data
   python3 -m venv venv
   ```

2. If Python reports that `venv` isn't available, run `sudo apt-get install -y python3-venv` and repeat the previous step.

3. Install the scoring packages:

   ```{code-block} bash
   :class: copy-code run-code

   venv/bin/pip install numpy pillow onnxruntime opencv-python-headless matplotlib
   ```

From here on, we use two Python commands. Scripts that open Isaac Sim (the ones that render frames) run as `./python.sh` from `~/isaacsim`, because that Python carries Isaac Sim's own packages. Every other script runs from `~/microduck/synthetic-data` as `venv/bin/python`, with this environment.

**Check:** `ls ~/microduck/synthetic-data` prints:

```{code-block} text
:class: terminal-output

datasets  milestones  models  scripts  training  venv
```

## Open Your Starting Scene

1. Launch Isaac Sim.

2. Open `~/microduck/synthetic-data/milestones/sdg-00-start.usda`.

   To use our own playroom from *Assembling the Playroom*, open `~/microduck/authoring/milestones/playroom.usda` instead. It needs the duck at `/World/Duck`, balls labeled `class: ball`, a person labeled `class: person` and toys labeled `class: toy`.

3. Save a copy as `~/microduck/synthetic-data/playroom_sdg.usda`.

   **Check:** The viewport shows the playroom with the duck, the play mat, the toys and the person.

4. Open the camera menu at the top of the viewport, which normally says **Perspective**.

5. Choose **Cameras > Camera**.

   ![Step 5: Open the Perspective menu, hover over Cameras, and select Camera. The viewport switches to the duck's head camera, about 25 cm above the floor, looking across the play mat toward the person's legs.](videos/00-switch-to-head-camera.mp4)

**Check:** the viewport looks across the playroom from about 25 cm above the floor. The top of the main ball shows at the bottom edge.

![The playroom through the duck's head camera: a colored play mat, yellow and blue toy crates against the wall, a small purple ball in the distance, the person's legs and shoes, and the top of the main ball at the bottom edge.](images/00-head-camera-view.jpg)

## If Something Doesn't Look Right

**The floor is gray, a ball is missing, or you see "The golf ball did not load":** Hugging Face returned HTTP 429. Wait about ten minutes, then open the scene again.

**If the playroom doesn't open,** you can use the provided milestone: open `~/microduck/synthetic-data/milestones/sdg-00-start.usda`.

