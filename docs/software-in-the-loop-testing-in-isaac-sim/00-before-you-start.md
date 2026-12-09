# Before You Start

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

This module builds on [Authoring Simulation-Ready Assets in Isaac Sim](../authoring-simulation-ready-assets-in-isaac-sim/index.md), which builds on Building. You don't need to have done either: if you're starting here, the box below sets you up from checkpoint files.

## Requirements

- Isaac Sim 6.2 and ROS 2 Jazzy. Isaac ROS 4.6 gives us ROS 2 Jazzy in a container that we enter with `isaac-ros activate`. [One-Time Setup](#install-isaac-ros-46) has the install steps.
- An internet connection. The playroom loads its floor and toys from Hugging Face each time Isaac Sim opens it.

```{include} ../_snippets/agent-tutor.md
```

## Get the Course Files

We get the files once, from [Get the Course Files](../index.md#get-the-course-files). This module uses two of the folders: `~/microduck/sil/` (the simulation script, the playroom scene and a few tools) and `~/microduck/ros2_ws/` (the ROS 2 packages).

:::{admonition} Starting here?
:class: tip
:name: sil-start-here

The module needs the duck and the playroom. The course files include the playroom as `~/microduck/sil/sil-02-start.usda`, and a script rebuilds the duck. The playroom scene loads the duck from `robot-import/my_microduck.usda`, so we build that first.

1. Rebuild the duck, once:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/isaacsim
   ./python.sh ~/microduck/robot-import/scripts/build_my_microduck.py
   ```

2. Check the detector, for *Swapping In Perception* only. It is `~/microduck/synthetic-data/models/duck_ball_person.onnx`. A file of about 77 MB means Git LFS fetched it, and a few hundred bytes means it didn't.
3. Finish [One-Time Setup](#one-time-setup). We install Isaac ROS, move the course folders into its workspace and build the ROS 2 packages once.
4. Open `~/microduck/sil/sil-02-start.usda`.

If we built our own playroom in Authoring, we can save it over `sil-02-start.usda` instead. It needs the duck at `/World/Duck`, the ball at `/World/Ball120` and the standing person at `/World/Person`.
:::

## One-Time Setup

### Install Isaac ROS 4.6

For Ubuntu 24.04 on x86_64 with Docker. For other platforms, such as Jetson, follow [Isaac ROS Getting Started](https://nvidia-isaac-ros.github.io/v/release-4.6/getting_started/index.html). Run every command on the host unless a step says otherwise.

1. Check the GPU driver:

   ```{code-block} bash
   :class: copy-code run-code

   nvidia-smi
   ```

   **Check:** the driver version is 595 or higher. If not, install a newer one with the [Ubuntu driver instructions](https://ubuntu.com/server/docs/how-to/graphics/install-nvidia-drivers/).

2. Install Docker Engine ("Install using the apt repository" in [Install Docker Engine on Ubuntu](https://docs.docker.com/engine/install/ubuntu/#install-using-the-repository)).

3. Install the NVIDIA Container Toolkit ("With apt: Ubuntu, Debian" in its [install guide](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html#with-apt-ubuntu-debian)).

4. Register the toolkit:

   ```{code-block} bash
   :class: copy-code run-code

   sudo nvidia-ctk runtime configure --runtime=docker
   sudo systemctl daemon-reload && sudo systemctl restart docker
   ```

5. Configure Docker to run without `sudo`. Other terminals pick this up after you log out and back in.

   ```{code-block} bash
   :class: copy-code run-code

   sudo usermod -aG docker $USER
   newgrp docker
   ```

6. Check that Docker sees the GPU:

   ```{code-block} bash
   :class: copy-code run-code

   docker info | grep -E "Runtimes|Default Runtime"
   docker run --rm hello-world
   docker run --rm --gpus all ubuntu:24.04 bash -lc 'echo "NVIDIA runtime OK"'
   ```

   **Check:** an `nvidia` runtime is listed, then `Hello from Docker!`, then `NVIDIA runtime OK`.

7. Create the Isaac ROS workspace:

   ```{code-block} bash
   :class: copy-code run-code

   mkdir -p ~/workspaces/isaac_ros-dev/src
   echo 'export ISAAC_ROS_WS="${ISAAC_ROS_WS:-${HOME}/workspaces/isaac_ros-dev/}"' >> ~/.bashrc
   source ~/.bashrc
   ```

   **Check:** `echo $ISAAC_ROS_WS` ends in `/workspaces/isaac_ros-dev/`.

8. Add the Isaac ROS apt repository:

   ```{code-block} bash
   :class: copy-code run-code

   sudo apt update && sudo apt install -y locales curl gnupg software-properties-common
   sudo locale-gen en_US en_US.UTF-8
   sudo update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
   export LANG=en_US.UTF-8
   sudo add-apt-repository -y universe
   ```

   ```{code-block} bash
   :class: copy-code run-code

   k="/usr/share/keyrings/nvidia-isaac-ros.gpg"
   curl -fsSL https://isaac.download.nvidia.com/isaac-ros/repos.key | sudo gpg --dearmor \
       | sudo tee -a $k > /dev/null
   f="/etc/apt/sources.list.d/nvidia-isaac-ros.list"
   sudo touch $f
   s="deb [signed-by=$k] https://isaac.download.nvidia.com/isaac-ros/release-4.6 noble main"
   grep -qxF "$s" $f || echo "$s" | sudo tee -a $f
   sudo apt-get update
   ```

   **Check:** the `apt-get update` output lists `isaac.download.nvidia.com/isaac-ros/release-4.6`.

9. Install the Isaac ROS CLI. Don't skip `init docker`.

   ```{code-block} bash
   :class: copy-code run-code

   sudo apt-get install -y isaac-ros-cli
   sudo isaac-ros init docker
   ```

   **Check:** `isaac-ros status` prints `mode: docker`.

10. Enter the container. The first run downloads the image.

   ```{code-block} bash
   :class: copy-code run-code

   isaac-ros activate
   ```

   **Check:** inside the container, `printenv ROS_DISTRO` prints `jazzy`.

11. If it stopped with "ISAAC_ROS_WS or ISAAC_DIR environment variable is not set", run `source ~/.bashrc` and retry.

12. Type `exit` to leave.

### Move the Course Files Into the Workspace

1. Move the folders into the workspace and link them back:

   ```{code-block} bash
   :class: copy-code run-code

   mkdir -p ~/workspaces/isaac_ros-dev/microduck
   mv ~/microduck/sil ~/microduck/ros2_ws ~/workspaces/isaac_ros-dev/microduck/
   ln -sfn ~/workspaces/isaac_ros-dev/microduck/sil ~/microduck/sil
   ln -sfn ~/workspaces/isaac_ros-dev/microduck/ros2_ws ~/microduck/ros2_ws
   ```

2. Copy the course policies into `sil/`. They're the walking policy and the kick policy, trained to work together. The `sha256sum` line checks that both copies are intact:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/microduck/sil
   cp policies/duck_walk.onnx policies/kick_right.onnx .
   sha256sum -c policies/duck_walk.onnx.sha256 policies/kick_right.onnx.sha256
   ```

   **Check:** the output is `duck_walk.onnx: OK` and `kick_right.onnx: OK`. If it says `FAILED`, Git LFS didn't fetch the files.

3. Run `git lfs pull` in the course repository.

4. Copy them again.

**Check:** `ls ~/microduck/sil` lists the `.py` files, `duck_walk.onnx`, `kick_right.onnx`, the `policies` folder and `sil-02-start.usda`. `ls ~/microduck/ros2_ws/src` lists `duck_demo` and `duck_perception`.

### Build the ROS 2 Workspace

1. Enter the container:

   ```{code-block} bash
   :class: copy-code run-code

   isaac-ros activate
   ```

2. Go to the workspace:

   ```{code-block} bash
   :class: copy-code run-code

   cd /workspaces/isaac_ros-dev/microduck/ros2_ws
   ```

3. Make the environment and install the packages:

   ```{code-block} bash
   :class: copy-code run-code

   python3 -m venv --system-site-packages venv
   source venv/bin/activate
   pip install onnxruntime opencv-python-headless "numpy<2"
   sudo apt-get install -y ros-jazzy-vision-msgs
   ```

4. Build:

   ```{code-block} bash
   :class: copy-code run-code

   colcon build --symlink-install
   source install/setup.bash
   ```

5. In every later container terminal, run:

   ```{code-block} bash
   :class: copy-code run-code

   isaac-ros activate
   source /workspaces/isaac_ros-dev/microduck/ros2_ws/venv/bin/activate
   source /workspaces/isaac_ros-dev/microduck/ros2_ws/install/setup.bash
   cd /workspaces/isaac_ros-dev/microduck/sil
   ```

**Check:** `ros2 pkg executables duck_demo` lists seven nodes (`ball_game`, `delivery_check`, `follow_person`, `frame_done`, `gt_perception`, `microduck_runner` and `person_tracker`). `python -c "import onnxruntime, rclpy; print(onnxruntime.__version__)"` prints a version number.

### Open the Terminals

We use three terminals: **Sim** on the host for Isaac Sim, and **ROS** and **Isaac ROS** inside the container. In each one, run these lines first. In the Sim terminal, run them before starting Isaac Sim.

```{code-block} bash
:class: copy-code run-code

export ROS_DOMAIN_ID=42
export FASTRTPS_DEFAULT_PROFILES_FILE=~/microduck/ros2_ws/src/duck_demo/config/fastdds_shm.xml
export FASTDDS_BUILTIN_TRANSPORTS=SHM
```

In the container, use this path for the second line:

```{code-block} bash
:class: copy-code run-code

export FASTRTPS_DEFAULT_PROFILES_FILE=/workspaces/isaac_ros-dev/microduck/ros2_ws/src/duck_demo/config/fastdds_shm.xml
```

**Check:** in the ROS terminal, `ros2 topic list` prints `/parameter_events` and `/rosout`.

:::{dropdown} Troubleshooting: no topics from Isaac Sim

- `echo $ROS_DOMAIN_ID $FASTRTPS_DEFAULT_PROFILES_FILE` must print the same ID and path in all three terminals.
- `id -u` must print the same number in the Sim terminal and the container.
- If Isaac Sim started before the `export` lines, close it and start it again from the Sim terminal.

:::

## Open Your Starting Scene

We open `~/microduck/sil/sil-02-start.usda` in Isaac Sim.

**Check:** The viewport shows the playroom with the duck, the blue ball and the standing person in place.

## If Something Doesn't Look Right

If the duck is missing, rebuild it with the script in the box and reopen the scene. If the floor is gray or a toy is missing, Hugging Face may have limited the downloads. Open the scene again once the limit lifts.
