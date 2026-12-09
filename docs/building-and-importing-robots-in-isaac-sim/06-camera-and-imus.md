---
pager-prev: 05-poses-on-a-stand
pager-next: 07-conclusion
---

# Camera and IMUs

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

The duck has a suite of onboard sensors that help it navigate and move around its environment. A **camera** gives us an image. An **IMU** (inertial measurement unit) measures acceleration and angular velocity. Even when the duck is still, its readings help show which way is up.

In the Microduck asset, `head_camera`, `imu` and `head_imu` are **markers**: small spheres showing where Pollen mounted each sensor. Markers identify locations but don't produce data. To test the camera, we'll place a ball 0.5 m in front of the duck and a person 1.8 m away. We'll use this same arrangement in the next module's playroom.

**Predict:** with the head level, will the head camera see the whole ball and the whole person?

:::{dropdown} Answer
No. The camera sits 25 cm above the floor and points straight ahead. The nearby ball is too low to fit in the image, so its bottom is cut off. The person extends above the frame, leaving only the legs visible.
:::

![Two images. On the left, a view from behind the duck in the playroom, with a blue ball half a meter in front of it and a woman standing farther away, facing it. On the right, the duck's head camera view: the woman's legs and shoes fill the top of the frame and only the top of the ball shows at the bottom edge.](images/06-overview-and-head-camera.jpg)

## Sensors and Frames

A **sensor prim** generates data while the simulation runs. We'll add each sensor at the origin of its link's sensor frame, so the head camera and head IMU sit under the head and the trunk IMU sits under the trunk. Each one then moves with the link it measures.

Microduck has a head camera and two IMUs, one in the body and one in the head. It also has an 8×8 time-of-flight range sensor.

First, we'll match the simulated head camera to the real duck's, using its 62° horizontal field of view and 1280 × 720 resolution. The next module then adds the camera's lens and noise characteristics.


An IMU reports measurements along its own axes. Even when the duck is standing still, its accelerometer reads about 9.81 m/s² along the axis pointing upward. This comes from the supporting force opposing gravity.

## Mount the Head Camera

![Screen recording of steps 5 to 8 of this section. We expand Duck in the Stage panel down through Geometry, trunk_base, neck, neck_pitch, yaw_roll_motion and jaw_soft to head_camera, then select its Camera child. The Property panel scrolls to Focal Length 17.437, Horizontal Aperture 20.955 and Vertical Aperture 11.787. We open Window > Viewports > Viewport 2, click its camera menu, which reads Perspective, and choose Cameras > Camera. Viewport 2 then shows the view from the head camera.](videos/06-head-camera-viewport-2.mp4)

If you imported the duck manually or with an agent, it has sensor markers but no working sensors. Run the script in step 4 to add a Camera and both IMUs at those markers. If you built the duck using `build_my_microduck.py`, those sensors are already present. Running the script again won't duplicate them.

1. Open your scene from [Poses on a Stand](05-poses-on-a-stand.md), `~/microduck/robot-import/05-poses.usda`.
2. Choose **File > Save As** to save it as `06-sensors.usda` in the same folder.
3. Choose **Window > Script Editor**, then **File > Open**.
4. Open `~/microduck/robot-import/scripts/06_add_sensors.py` and click **Run**. The script prints the paths of the camera and both IMUs. It is shown here:

   ```{literalinclude} ../../course-files/robot-import/scripts/06_add_sensors.py
   :language: python
   :lines: 16-
   ```
5. In the Stage panel, expand `Duck > Geometry > trunk_base > neck` and the folders below it down to `jaw_soft > head_camera`, and select `Camera`. On a duck from the agentic import, the folder under `neck` is `neck_pitch_1`, not `neck_pitch`.
6. In the Property panel, verify these settings: **Focal Length** `17.437`, **Horizontal Aperture** `20.955`, **Vertical Aperture** `11.787`. Together, they produce a 62° horizontal field of view at a 16:9 aspect ratio.

![The Property panel for the head Camera: under Lens, Focal Length 17.437 is outlined; under Horizontal Aperture, Aperture 20.955; under Vertical Aperture, Aperture 11.787.](images/06-head-camera-settings.png)

7. Choose **Window > Viewports > Viewport 2**.
8. In Viewport 2, click the camera menu at the top left, which reads **Perspective**, and choose **Cameras > Camera**.

**Check:** Viewport 2 looks forward from the duck's head, level, with the floor in the bottom part of the view.

## Add the Ball and the Person

![Screen recording of this section's steps 1 to 12. We choose Create > Shape > Sphere and rename it Ball, set its Radius to 0.06 and its Translate to 0.5, 0, 0.06, then right-click it to add Physics > Rigid Body with Colliders Preset and Physics > Mass, and set Mass to 0.044. We create an Xform named Person with Translate X 1.8 and Orient Z -90. We choose File > Add Reference, paste the F_Business_02 URL and click Add Reference, drag the new F_Business_02 prim onto Person, and reset its Translate and Rotate to 0. Viewport 2 then shows the person's legs and the top of the ball at the bottom edge.](videos/06-add-ball-and-person.mp4)

1. Choose **Create > Shape > Sphere**.
2. Rename it `Ball`. Viewport 2 goes black for a moment, because the new sphere surrounds the head camera. It comes back after the next step.
3. Set its **Radius** to `0.06` and its **Translate** to `(0.5, 0, 0.06)`. This places a 12 cm diameter ball on the floor, half a meter ahead of the duck.
4. Right-click `Ball` and choose **Add > Physics > Rigid Body with Colliders Preset**.
5. Right-click `Ball` again and choose **Add > Physics > Mass**. In the Property panel, set **Mass** to `0.044`.
6. Choose **Create > Xform**.
7. Rename it `Person`.
8. Set its **Translate** to `(1.8, 0, 0)` and **Orient** Z to `-90`, so the person faces the duck.
9. Choose **File > Add Reference**.
10. Paste this URL in the file name box and click **Add Reference**. The character appears as a new prim directly under `World`, not under `Person`, and Viewport 2 goes black again because the character is standing around the head camera:
   `https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/6.2/Isaac/People/Characters/F_Business_02/F_Business_02.usd`
11. In the Stage panel, drag the new `F_Business_02` prim onto `Person`.
12. Select `F_Business_02`. Reparenting preserves the character's world position. Reset its **Translate** to `(0, 0, 0)` and its **Rotate** to `(0, 0, 0)`. The character now stands at the `Person` transform, facing the duck.
13. **Predict:** press **Play**. With the head level, which parts of the ball and the person does Viewport 2 show?

**Check:** in Viewport 2, the person's legs fill the top half of the image and only the top of the ball shows at the bottom edge.

The character initially appears in its default pose, with its arms extended. `~/microduck/robot-import/building-06-end.usda` uses a standing pose with the arms lowered. That's the pose shown in this page's images, so your viewport will look slightly different.

## Point the Camera With the Head

1. With the scene playing, open the Script Editor, open `~/microduck/robot-import/scripts/05_pose_keys.py` from [Poses on a Stand](05-poses-on-a-stand.md) (or your edited copy if you did its challenge), and click **Run**.
2. **Predict:** click in Viewport 1 and press **3** to look up. What changes in Viewport 2?
3. If you did the look-down challenge, press **4** to look down.
4. Press **1** to stand again.

![Three head camera views. Looking up: the person from the waist up, against the wall, and no ball. Head level: the person's legs, and only the top of the ball at the bottom edge. Looking down: the whole ball in the middle of the frame, with the person's feet behind it.](images/06-head-camera-poses.jpg)

**Check:** looking up, the person is in view from the waist up and the ball is gone. Looking down, the whole ball is in the middle of the image.

At these distances, no single head pose shows both the entire ball and the entire person.

## Read the IMUs

1. With the scene playing and the duck standing, open `~/microduck/robot-import/scripts/06_read_imus.py` in the Script Editor (**File > Open**) and click **Run**. After half a second, it prints each IMU's acceleration in that sensor's local axes.

   ```{literalinclude} ../../course-files/robot-import/scripts/06_read_imus.py
   :language: python
   :lines: 16-
   ```

   Your output should look like this, with the trunk IMU as `imu`:

   ```{code-block} text
   :class: terminal-output

   head_imu  x   9.81  y  -0.04  z   0.10  m/s^2
   imu       x   0.00  y   0.00  z   9.81  m/s^2
   ```

2. **Predict:** the trunk IMU, printed as `imu`, has its z axis pointing up. Which axis of each IMU reads about 9.8 m/s²?
3. Press **3** to look up.
4. Run the snippet again.

**Check:** standing, the trunk IMU (`imu`) reads `x 0.00 y 0.00 z 9.81`, and the head IMU (`head_imu`) reads about `x 9.81 y -0.04 z 0.10`. The head IMU is mounted sideways, so its x axis points upward.

**Check:** looking up, the head IMU's reading turns to about `x 8.35 z -5.13`, because rotating the head changes how the acceleration caused by gravity is distributed across its axes. The trunk IMU still reads `z 9.81`, because the trunk didn't move.

## Camera on the Wrong Link

Imagine attaching the camera under `trunk_base`, at the same place in the world as `head_camera`. With the head level, the image looks identical. But when we press **3** to look up, the camera view doesn't change.

![Two head camera views from a camera mounted on the trunk instead of the head: head level, showing the person's legs and the top of the ball, and after the look-up pose, showing exactly the same picture.](images/06-camera-on-trunk.jpg)

Although this camera sits at the head's location, it follows `trunk_base` instead of the head. Turning the head doesn't move the trunk, so the camera stays still. If a sensor doesn't respond as expected, first check its parent link in the Stage panel. Then inspect its settings.

## Turn On Instanceable

The duck is finished, so we turn on **Instanceable** for its parts. An [instanceable](https://docs.nvidia.com/learn-openusd/latest/asset-modularity-instancing/what-is-instancing.html) prim shares one composed copy of its contents with every identical prim. In other words, Instancing allows identical prims to share the same underlying content rather than keeping a separate copy for each one.

This is especially useful when we simulate many robots at once. Instead of loading and storing the same meshes for every duck, USD can reuse them, reducing memory usage and loading times. Instancing is highly recommended for large-scale simulations in Isaac Lab (see the [instanceable assets tutorial](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/isaac_lab_tutorials/tutorial_instanceable_assets.html)), but is not necessary when simulating a single robot.

The trade-off is that we lose some flexibility when editing individual instances. We can still change properties on the instance root, but we cannot directly modify its descendants, such as individual meshes or joints, from the scene. This is why we finish configuring the duck before enabling instancing. We want to make all the necessary changes while its parts are still individually editable.

:::{admonition} Editor's note
:class: note
The course content is built around working with one Microduck, however we challenge you to adapt course material to simulate multiple Microducks simultaneously. Instancing will come in handy there! For more details, see [Isaac Lab's tutorial on instanceable assets](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/isaac_lab_tutorials/tutorial_instanceable_assets.html).
:::

1. Open `~/microduck/robot-import/scripts/turn_on_instanceable.py` in the Script Editor (**File > Open**) and click **Run**.

   ![Screen recording of this step. The cursor opens Window > Script Editor, then File > Open, goes to the building scripts folder and opens turn_on_instanceable.py. It clicks Run. The log prints how many parts became instanceable, then 0 differences. We expand Duck, Geometry and trunk_base in the Stage panel to show the parts.](videos/06-turn-on-instanceable.mp4)

**Check:** the script prints how many parts are instanceable (75 for the agentic duck, 96 for the URDF duck) and `0 differences`. The Stage panel shows an instance icon on each part. Your edits are still there, because the script moved them into `my_microduck_parts.usda` beside your duck file.

If a script run stops with `values changed`, an edit lives in a scene file and not in `my_microduck.usda`. Make that edit in `my_microduck.usda` and run the script again. It saves nothing when it stops.

## Practice

### Challenge

Keep the duck's head level. Move the ball farther away until the entire ball just fits inside the head camera's view.

**Pass mark:** in Viewport 2, the whole ball shows, with no part cut off by the bottom edge, and moving it 10 cm closer cuts it off again.

:::{dropdown} Reference solution
Set the ball's **Translate** X to about `0.8`, keeping Y `0` and Z `0.06`. At approximately 0.8 m, the ball is just inside the bottom of the frame. At 0.5 m, part of it is cut off. At 1.0 m, the entire ball appears farther up the image.

We can estimate this distance from the camera geometry. The camera is 0.25 m above the floor, and its vertical field of view is about 37°. The bottom edge of its view therefore meets the floor approximately 0.25 / tan(18.7°) ≈ 0.74 m ahead. Because the ball touches the floor, it becomes fully visible slightly beyond that point.
:::

### Check Your Understanding

**Question 1.** A camera on a wheeled robot shows the floor when it should show the shelf ahead. Name two causes, one in the mount and one in the camera itself, and how you'd tell them apart.

:::{dropdown} Answer
The camera may be tilted downward or attached to a link that tilts. Check its parent and orientation in the Stage and Property panels. Alternatively, an incorrect focal length or aperture could make its field of view too wide. Compare those settings with the camera's specifications.

Use the shelf as a clue. If it's centered but unusually small, suspect the field of view. If it's pushed above the frame, suspect the camera's pitch.
:::

**Question 2.** A robot arm has an IMU in its wrist. You raise the arm, and the IMU's reading doesn't change. What do you check first?

:::{dropdown} Answer
First, inspect the IMU prim's parent. If it's attached to the robot base or world rather than the wrist, it won't follow the wrist's motion. Next, confirm that the simulation is playing, because the IMU only reports data during Play.
:::

## Key Takeaways

- A marker identifies where to mount a sensor; the sensor prim placed there produces data.
- Attach each sensor to the link it needs to follow. A camera under `trunk_base` won't turn with the head, so check parent links when sensor behavior seems wrong.
- Verify what the camera sees in its own viewport. An overhead view can't show what's actually inside the camera frame.
- Interpret IMU readings in the sensor's local axes. At rest, the upward-pointing axis reads about 9.81 m/s².

## Go Further

- The duck also has an 8×8 time-of-flight range sensor at its `tof` marker. Isaac Sim's physics raycast sensors, under **Create > Sensors > Physics Raycast Sensor**, can stand in for it.
- In the next module, you'll configure the camera to match its specifications and build a playroom around the duck.

If your scene doesn't work, start from the milestone `~/microduck/robot-import/building-06-end.usda`. Open it. It's the scene from [Poses on a Stand](05-poses-on-a-stand.md) plus the ball and the person.
