---
pager-prev: 01b-testing-props
pager-next: 03-reconstructed-assets
---

# Sensor Assets

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

The Microduck sees the playroom through the camera on its head. To use that view reliably, the camera needs the right settings and orientation. An incorrect field of view changes the ball’s apparent size; a camera pointed the wrong way might not see the ball at all.

```{figure} images/02a-head-camera-view.jpg
:alt: The head camera's 1280 by 720 view at the duck's standing pose. The camera is level, 26 cm above the floor. The play mat's colored tiles fill the lower third, the wall the rest, and the person across the room is visible from the waist down. The top of the 12 cm ball just shows at the bottom edge.
:width: 100%

The view from the camera you'll build and mount on the duck in this lesson.
```

## What You Need for This Lesson

- This lesson builds on [Traditional Assets](01-traditional-assets.md), whose workflow we reuse for the camera asset. You don't need to have done it.
- Build the camera in a new stage and save it as a separate asset. To mount it on the duck, start with `~/microduck/authoring/milestones/authoring-02-start.usda`. It loads three files that sit beside it: `duck_colors.usda`, `person_idle_pose.usda` and `toys_layout.usda`. Your folders should look like this:

  ```{code-block} text
  :class: view-code

  ~/microduck/
  ├── robot-import/
  │   └── my_microduck.usda            your duck from the Building module
  └── authoring/
      ├── assets/
      │   └── head_camera/
      │       └── head_camera.usda     you make this in Build the Camera
      └── milestones/
          ├── authoring-02-start.usda
          ├── duck_colors.usda
          ├── person_idle_pose.usda
          ├── toys_layout.usda
          └── 02-head-camera.usda      you make this in Mount the Camera
  ```

  The milestone contains the playroom floor, ball, person, and the duck you built at `~/microduck/robot-import/my_microduck.usda`. The floor and person load from our servers, so you’ll need an internet connection.

## Sensor Assets

A **sensor asset** is a sensor saved in its own USD file. Sensor assets are unique because, depending on the type of sensor, we might need different information about how it should behave in simulation. A camera needs its lens values and field of view. An IMU needs its noise and update rate. A LiDAR needs its scan pattern and range. We use the specifications of a real device to configure our simulated version.

## Spec to Attributes

Before any math, we read the spec. Here are the specs of the real Microduck camera:

| Spec item | Value |
| --- | --- |
| Sensor | Sony IMX219 |
| Horizontal field of view | 62° |
| Capture mode | 1920 × 1080 |

Some of these lines set values in our camera file. Try these before reading on.

1. Which line gives the angle the camera must cover?
2. Which line gives the shape of the image?
3. Which camera attribute does the spec leave out?

:::{dropdown} Answers

1. **Horizontal field of view**, 62°. It sets the ratio of focal length to horizontal aperture.
2. **Capture mode**, 1920 × 1080. Its 16:9 ratio sets the vertical aperture.
3. **Clipping Range**. The spec says nothing about how near or far the camera sees, so we choose it.

The sensor name tells us which device we're simulating, but it doesn't set any attribute.

:::

The table below turns those lines into camera attributes.

| Spec line | Camera attribute | Value | Why |
| --- | --- | --- | --- |
| 62° horizontal field of view | **Focal Length** and **Horizontal Aperture** | 17.437 mm and 20.955 mm | 2 · atan(20.955 / (2 · 17.437)) = 62.0° |
| 16:9 image (1920 × 1080 mode) | **Vertical Aperture** | 11.787 mm | 20.955 × 9 / 16, so pixels stay square |
| Rendered at 1280 × 720 | none on the camera | set on the render product | USD cameras have no resolution attribute |
| (not in the spec) | **Clipping Range** | 0.01 to 50 m | nearer than anything the head sees; farther than any room |

```{figure} images/02-fov-diagram.svg
:alt: A top-down view of a pinhole camera. On the left a vertical sensor bar is marked as the horizontal aperture, 20.955 mm. A lens point sits to its right, 17.437 mm away, marked as the focal length. Two rays run from the sensor's top and bottom ends through the lens point and spread out to the right, and an arc between them is labeled 62°, the horizontal field of view. A side panel shows the 16:9 sensor as a rectangle 20.955 mm wide and 11.787 mm tall, with the vertical aperture worked out as 20.955 × 9 / 16 so pixels stay square. A box along the bottom gives the formula FOV = 2 · atan(aperture / (2 · focal)), which works out as 2 · atan(20.955 / (2 · 17.437)) = 62.0°.
:width: 100%

Horizontal aperture and focal length together determine the 62° field of view. We’ll configure both values.
```

The Microduck’s camera module has a horizontal field of view of 62°.

Field of view depends on the *ratio* of aperture to focal length, not on either number alone. Different combinations can therefore produce the same 62° view. We’ll keep the default horizontal aperture of 20.955 mm and adjust the focal length. For comparison, a wider 90° field of view would require a shorter focal length:

```text
focal = 20.955 / (2 · tan 45°) = 10.48 mm
```

Why isn’t image resolution part of the camera asset? The asset defines the optics, whereas the output resolution depends on how the images will be used. A **render product** specifies the resolution when a tool, such as a detector’s data pipeline, renders the camera view.

## Build the Camera

First, we’ll create a Camera prim at the stage root. Later, we’ll reference it onto the camera prim already defined on the duck.

1. Choose **File > New**.
2. Choose **Create > Camera**. It lands under **World**.
3. Rename it `head_camera`.
4. Choose **Edit > Unparent** so its path is `/head_camera`.

   ![A new stage with World and Environment in the Stage panel. The cursor opens the Create menu, holds on Camera and clicks it; a camera appears in the viewport and a Camera row appears under World. The cursor double-clicks the Camera row and types head_camera, then opens the Edit menu, holds on Unparent and clicks it. The head_camera row moves to the root of the Stage tree, beside World and Environment.](videos/02-create-camera.mp4)

5. Select **World**, right-click it and choose **Delete**. Do the same for **Environment**. Click the row before you right-click.
6. Right-click `head_camera` and choose **Set as Default Prim**.
7. Right-click it again and choose **Set Kind > component**.
8. In the **Property** panel's **Camera** section, set **Lens > Focal Length** to 17.437.
9. Check that **Horizontal Aperture > Aperture** reads 20.955.
10. Set **Vertical Aperture > Aperture** to 11.787.
11. Under **Clipping**, set **Clipping Range** to 0.01 and 50.

   ![The Property panel's Camera section for head_camera. Lens > Focal Length reads 17.437 (1), Horizontal Aperture > Aperture reads 20.955 (2), Vertical Aperture > Aperture reads 11.787 (3), and Clipping Range reads 0.01 to 50.0 (4), each boxed and numbered.](images/02-camera-lens-fields.png){w=575px}

12. Set **Translate** to (0, 0, 0) and **Orient** to (0, 0, 0). A new Camera starts with Orient (90, 90, 0), so reset this value. We’ll set the mounting rotation after attaching the camera to the duck.
13. Create the folder `~/microduck/authoring/assets/head_camera/`.
14. Choose **File > Save As**.
15. Save to `~/microduck/authoring/assets/head_camera/head_camera.usda`.

**Check:** run this in **Window > Script Editor**:

```{code-block} python
:class: copy-code

import omni.usd
from pxr import UsdGeom
cam = UsdGeom.Camera(omni.usd.get_context().get_stage().GetPrimAtPath("/head_camera"))
print(cam.GetCamera().GetFieldOfView(cam.GetCamera().FOVHorizontal))
```

The result should be approximately 62.0014°, consistent with the 62° specification. You can also compare your asset with the reference `~/microduck/authoring/reference/head_camera.usda`.

## The Head Camera Frame

Correct lens settings aren’t enough: the camera must also point in the right direction. The duck’s robot description already includes a mounting frame on its head. We’ll attach our camera there.

The head camera frame lives at `/World/Duck/Geometry/trunk_base/neck/neck_pitch/yaw_roll_motion/jaw_soft/head_camera`. Because this frame belongs to the robot description, it follows the duck’s neck as it moves.

![The Stage panel deep inside the duck's tree, with the head_camera frame and the Camera under it boxed; Camera is selected. Below, the Property panel's Prim Path field is boxed and reads /World/Duck/Geometry/trunk_base/neck/neck_pitch/yaw_roll_motion/jaw_so…, cut off by the panel's width.](images/02-head-camera-frame.png){w=575px}

The previous module placed a basic camera at `.../head_camera/Camera`. That Camera prim belongs to the duck’s referenced file, so we won’t modify the source directly. Instead, we’ll add a reference to our new sensor asset on the existing prim. This supplies the lens settings without changing where the camera attaches to the head.

A USD camera looks along its local −Z axis, with local +Y pointing up in the image. The head camera frame uses different axes, so without a mounting rotation the camera looks straight down at the floor. After the mount rotation, it looks level and forward along the duck’s +X axis, which is world +X when the duck faces +X.

## Mount the Camera

1. Open `~/microduck/authoring/milestones/authoring-02-start.usda`.
2. Save it as `~/microduck/authoring/milestones/02-head-camera.usda`. It references your duck from the Building module, with the ball (`Ball120`) and the person in place.
3. In the **Stage** panel, expand **Duck > Geometry > trunk_base > neck > neck_pitch > yaw_roll_motion > jaw_soft > head_camera** and select **Camera**.
4. Right-click it, then choose **Add > Reference** and select `~/microduck/authoring/assets/head_camera/head_camera.usda`.
5. In the **Property** panel, **Focal Length** now reads 17.437 and **Orient** reads (0, 0, 0). Set **Orient** to (90, −90, 0).
6. Choose **Window > Viewports > Viewport 2**.
7. Click its camera button (it reads **Perspective**) and choose **Cameras > Camera**. The scene contains multiple cameras, so select the one named `Camera`.

**Check:** Viewport 2 should show a level view of the play mat in front of the duck, including the person’s legs.

![The playroom opens with the duck on the play mat. In the Stage panel, Duck is expanded through Geometry, trunk_base, neck, neck_pitch, yaw_roll_motion, jaw_soft and head_camera until Building's Camera shows. Camera is selected and right-clicked, and Add > Reference opens the Select Reference dialog. In it, assets and then head_camera are opened, head_camera.usda is picked, and Select adds the reference. The Property panel now shows Focal Length 17.437, Horizontal Aperture 20.955, Vertical Aperture 11.787 and Clipping Range 0.01 to 50, all from the asset, and Orient reads (0, 0, 0). Orient is set to (90, -90, 0). Window > Viewports > Viewport 2 opens a second viewport, and Perspective > Cameras > Camera switches it to the head camera. Viewport 2 shows a level view along the play mat to the person's legs, with the top of the ball just showing at the bottom edge. Ball120's Translate X is then increased, and the ball comes into view below the center of Viewport 2.](videos/02b-mount-and-look-through-the-head-camera.mp4)

## Look Through It

1. In Viewport 2, looking through `Camera`, find the ball at the duck's feet. Only its top shows, at the bottom edge.

When the duck stands still, its camera is 0.256 m above the floor and looks straight ahead. The bottom edge of the image points downward by half the vertical field of view. We can use that angle to find the nearest visible point on the floor:

```{code-block} text
:class: view-code

vertical FOV = 2 · atan(11.787 / (2 · 17.437)) = 37.3°
bottom edge  = 37.3° / 2 = 18.7° below level
floor point  = 0.256 / tan 18.7° ≈ 0.76 m ahead
```

The ball is only 0.5 m in front of the duck, but the camera does not see the floor until about 0.76 m ahead. That explains why only the top of the 12 cm ball appears. As the duck walks, its neck tilts the head downward, bringing the nearby floor into view.

2. Select `Ball120`.
3. Set **Translate** X to 1.08. The camera is about 8 cm ahead of the duck’s center, so this places the ball 1.0 m in front of the camera.

**Check:** the ball is in frame, a little below the center of the image.

```{figure} images/02b-ball-at-1m.jpg
:alt: The head camera's view with the 12 cm ball one meter ahead on the play mat, centered left to right and below the middle of the image, in front of the wall.
:width: 100%

The ball 1.0 m ahead of the head camera.
```

## Practice

### A Wide-Angle Camera

Suppose the real camera module had a 120° horizontal field of view. What would our simulated camera show differently from that real lens, and what would we add to the sensor asset to match it?

:::{dropdown} Answer

At 120°, the pinhole model stretches objects near the edges of the image. A real wide-angle lens also typically bends straight lines. Reproducing that effect would require a lens-distortion model.

:::

### Ball Width in Pixels

In a 1280 × 720 render, measure the ball’s width in pixels at 1.0 m and 2.0 m in front of the camera. Compare both measurements with the widths predicted from the field of view. Each should be within 10% of the prediction.

:::{dropdown} Reference solution

Start by predicting the ball’s apparent width. Half of the 1280-pixel image is 640 pixels, corresponding to half the horizontal field of view (31°). We can use those values to calculate focal length in pixels. For a 0.12 m ball at distance d, the approximate image width is that focal length multiplied by 0.12 / d.

```{code-block} text
:class: view-code

focal length = 640 / tan 31° ≈ 1065 px
width        = 1065 × 0.12 / d
               128 px at 1.0 m, 64 px at 2.0 m
```

Before measuring, select `/World/Person` and untick **Active** in the **Property** panel, because at 2.0 m the person’s shoes would block the ball. Move the ball to X 1.08. In **Window > Script Editor**, choose **File > Open**, open `~/microduck/authoring/measure_ball_width.py` and click **Run**. The script renders the head camera at 1280 × 720 and measures the ball’s bounding box using its existing `class: ball` label. Move the ball to X 2.08 and run it again.

```{literalinclude} ../../course-files/authoring/measure_ball_width.py
:language: python
:lines: 16-
```

Expect approximately 124 px at 1.0 m and 62 px at 2.0 m, both within 4% of the predicted values.

```{figure} images/02b-ball-at-2m.jpg
:alt: The head camera's view with the ball two meters ahead, smaller and closer to the image center than at one meter.
:width: 100%

The ball 2.0 m ahead: half the width it had at 1.0 m.
```

:::

### Check Your Understanding

Balls come in different sizes. Why can’t the duck reliably calculate their distance from pixel width alone? What does it use instead?

:::{dropdown} Answer

Pixel width depends on both the ball’s diameter and its distance. Without knowing the real diameter, the measurement is ambiguous: a 5 cm ball at 1 m can appear the same width as a 12 cm ball at 2.4 m. Instead, the duck finds the point where the ball touches the floor in the image and projects a ray through that point onto the floor plane. This uses camera height and orientation rather than ball diameter.

:::

If the duck tilts its head down by 20°, how does the nearest visible floor point change?

:::{dropdown} Answer

Tilting the head down brings the nearby floor into view. The bottom edge of the image points 20° farther downward, so its viewing ray meets the floor closer to the duck:

```text
angle       = 18.7° + 20° = 38.7° below level
floor point = 0.256 / tan 38.7° ≈ 0.32 m ahead
```

The ball at 0.5 m is now within the camera’s view.

:::

## Key Takeaways

- Configure a sensor from the device specification, then calculate its field of view to verify the settings.
- Keep the sensor in a separate file so you can mount, replace, or reuse it without editing the robot asset.
- A robot’s mounting frame may use different axes from a USD camera. Set the mounting rotation, then inspect the camera view before making measurements.

## Go Further

- Add a depth output to the same camera and compare what the duck could do with it. The real duck has no depth sensor.
