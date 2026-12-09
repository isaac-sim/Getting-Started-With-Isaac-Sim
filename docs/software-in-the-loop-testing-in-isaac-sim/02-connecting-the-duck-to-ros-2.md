---

pager-prev: 01-whats-in-the-loop

pager-next: 03-walking-with-a-learned-policy

---

# Connecting the Duck to ROS 2

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

Press **Play**. In less than a second, the duck collapses.

**Predict:** What's missing?

:::{dropdown} Answer

No controller is sending joint commands, and the duck cannot hold its starting pose on its own.

:::

We start from `~/microduck/sil/sil-02-start.usda` and save the result as `sil-02-ros.usda`.

## Nodes, Topics and Messages

With `sil-02-start.usda` open and not playing, `ros2 topic list` shows only `/rosout` and `/parameter_events`. ROS 2 knows nothing about the duck yet.

The output is shown below.

```{code-block} text
:class: terminal-output

learner@workstation:~/microduck/sil$ ros2 topic list
/parameter_events
/rosout
```

In ROS 2, **nodes** communicate by exchanging messages on named **topics**. A publisher sends messages; a subscriber receives them.

The ROS 2 bridge connects Isaac Sim to this network. Inside Isaac Sim, an **Action Graph** connects the nodes that publish and subscribe. Each graph begins with an **On Playback Tick** node, which triggers the graph once per simulation step while the scene is playing.

## Simulation Time

The trained walking policy was stepped every 20 ms of **simulation time** (50 Hz). That means the control loop must use the simulation clock, not the computer's wall clock. If Isaac Sim runs slower than real time, a wall-clock loop would send commands too frequently relative to the simulation.

Every node in this module starts with `use_sim_time:=true`, which makes it read the time from `/clock`.

## Publish the Clock

1. Choose **Tools > Robotics > ROS 2 OmniGraphs > Clock**.

2. Set the graph path to `/Graph/ROS_Clock`.

3. Press **Play**.

![The Tools menu open in Isaac Sim, with green boxes numbered in click order: 1 Tools, 2 Robotics, 3 ROS 2 OmniGraphs, then the helpers 4 Clock, 5 Joint States and 6 Camera](images/02-menu-ros2-omnigraphs.png)

**Check:** `ros2 topic hz /clock` shows a steady rate. When you press **Stop**, the button below Pause on the toolbar at the left edge of the Viewport, `/clock` disappears.

## What the Duck Can Sense

The walking policy needs the duck's body orientation and joint positions. The perception system needs images from the head camera and the camera's position and orientation.

The duck publishes three kinds of data:

- **Body orientation.** The IMU in the trunk reports angular velocity and gravity. It helps the walking policy detect when the body tilts.
- **Joint states.** The duck's 14 revolute joints each report a position and a velocity. Each joint is carried by name, in `/joint_states`.
- **Head camera.** The camera sits in the duck's head, with the same 62° horizontal field of view as the real camera module. We select it in the Stage panel when we set up the camera graph.

Perception also needs to know where that camera is, and TF answers that. TF is ROS 2's transform library. It tracks a robot's coordinate frames as a tree over time, so any node can convert a point from one frame to another. Perception reads the chain `odom`, `base_footprint`, `head_camera_optical`.

The last frame, `head_camera_optical`, is the camera's optical frame, the one the image itself is measured in. It moves with the neck and head joints, so perception looks it up in TF on every image.

```{figure} images/02-tf-frames.svg
:alt: Three frames in a chain, as view_frames shows them: odom, the fixed world frame; base_footprint, on the floor under the duck; and head_camera_optical, which moves with the neck and head joints. Perception looks up the transform from odom to head_camera_optical at each image's timestamp. TF is published at 50 Hz on sim time. The IMU's messages carry the frame trunk_base, the duck's body.
:width: 100%


```

## Publish the IMU and Joint States

The **Joint States** helper builds one graph that publishes `/joint_states` and subscribes to `/joint_command`.

1. Choose **Tools > Robotics > ROS 2 OmniGraphs > Joint States**.

2. Keep the graph path `/Graph/ROS_JointStates`.

3. Select `/World/Duck/Geometry/trunk_base`, the duck's articulation root, in the Stage panel, and press **Add** next to **Articulation Root**.

4. Tick **Publisher** and **Subscriber**, leave **Move Robot?** ticked, and press **OK**.

![The ROS2 Joint States Graph dialog with numbered boxes: 1 Graph Path, 2 the Articulation Root field, 3 its Add button, 4 the Publisher checkbox, 5 the Subscriber checkbox, 6 OK](images/02-joint-states-dialog.png)

The IMU has no helper, so we open `~/microduck/sil/02_imu_graph.py` in the Script Editor (**Window > Script Editor**, then **File > Open**) and run it once.

The script builds `/Graph/ROS_Imu`, where On Playback Tick triggers **Isaac Read IMU** on the trunk IMU. **ROS2 Publish Imu** then sends the reading on `/imu` in frame `trunk_base`, stamped with simulation time.

Press **Play**.

The duck collapses again. This is expected: the walking policy will not run until the next lesson.

**Check:** `ros2 topic echo /imu --once --field linear_acceleration` prints x, y and z values whose combined length is about 9.8, the size of gravity. The individual x, y, and z values change as the duck tilts. Without a controller, it will slump.

The output is shown below.

```{code-block} text
:class: terminal-output

learner@workstation:~/microduck/sil$ ros2 topic echo /imu --once --field linear_acceleration
x: 0.018327227077324305
y: 0.5559685486067952
z: 9.794215804354536
---
```

**Check:** `/joint_states` lists 14 names.

The names come in the USD order, as shown below.

```{code-block} text
:class: terminal-output

learner@workstation:~/microduck/sil$ ros2 topic echo /joint_states --once --field name
- left_hip_yaw
- neck_pitch
- right_hip_yaw
- left_hip_roll
- head_pitch
- right_hip_roll
- left_hip_pitch
- head_yaw
- right_hip_pitch
- left_knee
- head_roll
- right_knee
- left_ankle
- right_ankle
---
```

## Publish the Head Camera and TF

The **Camera** helper initially points to the viewport camera. Change it to use the duck's head camera.

1. Choose **Tools > Robotics > ROS 2 OmniGraphs > Camera**.

2. Set the graph path to `/Graph/ROS_Camera`.

3. In the Stage panel, expand the duck's head and select the **Camera** prim under `head_camera`. Press **Add** next to **Camera Prim**.

   :::{dropdown} Full prim path

   `/World/Duck/Geometry/trunk_base/neck/neck_pitch/yaw_roll_motion/jaw_soft/head_camera/Camera`

   :::

4. Set the frame ID to `head_camera_optical` and the RGB topic to `/duck/head_camera/image_raw`.

5. Clear **Depth**, since only the color image is needed, and press **OK**.

![The ROS2 Camera Graph dialog at its defaults, with numbered boxes on the fields we change: 1 Graph Path, 2 Camera Prim, 3 its Add button, 4 Frame ID, 5 RGB Topic, 6 the Depth checkbox to clear, 7 OK](images/02-camera-dialog.png)

For now, the helper publishes a 1280×720 image every rendered frame. Starting in the next lesson, the simulation script will publish to the same topic at 640×360 and 10 Hz, the resolution and rate used by perception.

Next we add the TF publisher.

1. Choose **Tools > Robotics > ROS 2 OmniGraphs > TF Publisher**.

2. Add `/World/Duck/Geometry/trunk_base` as the target prim and press **OK**.

This graph publishes a `world` frame and one frame per duck link, such as `trunk_base`, `neck` and `jaw_soft`. The `odom` and `base_footprint` frames that perception needs come from our simulation script in later lessons.

**Check:** In the ROS terminal, `ros2 run tf2_ros tf2_echo world jaw_soft` prints a transform, and `ros2 topic hz /duck/head_camera/image_raw` reports a steady rate.

To view the camera feed, install the image viewer in the container (only needed once): `sudo apt-get install -y ros-jazzy-rqt-image-view`. Then run `ros2 run rqt_image_view rqt_image_view /duck/head_camera/image_raw`, You should see the playroom from the duck's low-mounted head camera.

![A 640×360 frame from /duck/head_camera/image_raw: the play mat and the blue ball close in front, and the standing person's legs and shoes behind it against the playroom wall, with toy crates along the wall to the left and right](images/02-head-camera-image.jpg)

## Joint Commands by Name

`/joint_command` is a `sensor_msgs/JointState` message with `name` and `position` filled in. Why names? The USD joint order is interleaved and differs from the policy's order, the one stored in the policy's ONNX file. A node that maps by index would move the wrong joint.

```{figure} images/02-joint-order.svg
:alt: Left, the order Isaac Sim publishes in /joint_states, which follows the USD file and interleaves the legs and the head: left_hip_yaw, neck_pitch, right_hip_yaw, left_hip_roll, and so on. Right, the policy's order: the five left-leg joints, then the four neck and head joints, then the five right-leg joints. Lines join each name to the same name in the other list. Only left_hip_yaw, head_yaw and right_ankle sit at the same index.
:width: 100%

The same 14 joints in two orders. Only three keep their index.

```

## Turn the Head

The Joint States helper's subscriber already passes `/joint_command` to an **Articulation Controller** on `/World/Duck/Geometry/trunk_base`. That node applies the commanded positions to the duck's joints. We'll send it one command by name. With no walking policy yet, the duck slumps while you do this, and only the head joint follows the command.

1. With the scene playing, run this in the ROS terminal:

   ```{code-block} bash
   :class: copy-code run-code

   ros2 topic pub --once /joint_command sensor_msgs/msg/JointState "{name: [head_yaw], position: [0.8]}"
   ```

**Check:** The head turns to one side, and `head_yaw` in `/joint_states` moves toward 0.8 rad.

Save the file as `sil-02-ros.usda`.

## Practice

### Challenge

Make a second IMU publisher with the Read IMU node's **readGravity** input turned off, on the topic `/imu_no_gravity`. Before you press **Play**, predict the length of its linear acceleration while the duck lies still. Pass mark: both topics publish at the same rate, and your prediction matches the reading.

:::{dropdown} Solution

Copy `02_imu_graph.py`, change the graph path to `/Graph/ROS_ImuNoGravity`, the topic to `imu_no_gravity` and `readGravity` to `False`, and run it. With gravity left out, a duck at rest reads close to 0, where `/imu` reads about 9.8.

:::

### Check Your Understanding

1. The simulation runs at half real time. What happens to a node that times its 50 Hz loop on the wall clock?

   :::{dropdown} Answer

   The node still runs every 20 ms of wall-clock time, but only 10 ms passes in the simulation between steps. The policy therefore receives updates twice as often as expected in simulation time.

   :::

2. A new robot's joint list changes after a re-import. Which of your nodes break if they map by index, and which break if they map by name?

   :::{dropdown} Answer

   Nodes that rely on joint indices may command the wrong joints after reordering. Nodes that match by name continue to work, provided the joint names do not change.

   :::

## Key Takeaways

- `/joint_command` carries joint names because the USD order and the policy's order differ.

- When the wrong joint moves, check the names first, then whether a node assumes an order, and then whether the values are in radians.

- When nothing arrives, check that `/clock` is publishing first, then the topic names.

## Go Further

- Try `isaacsim.ros2.control` with a ros2_control controller as an alternative to the Articulation Controller.
