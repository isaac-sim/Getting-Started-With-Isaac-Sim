---
pager-prev: 04a2-driving-and-testing-your-duck
pager-next: 06-camera-and-imus
---

# Poses on a Stand

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

We want to command the duck's joints: stand, sit, look up. The imported duck already has drives on all 14 of them, so let's place it on the floor in its standing pose and press **Play**.

**Predict:** does it stand?

:::{dropdown} Answer

It tips over, even though its drives hold the joints in their standing pose.

:::

So we'll hold it up.A drive holds an angle, but it can't keep the duck's weight over its feet. We'll talk about how to set up a controller to help the duck balance in later modules. Until then we'll use a **stand**: a fixed joint that holds the trunk in place while the legs and head stay free. That lets us drive the joints, switch poses, and test the sensors without worrying about balance. Here it is on the stand, switching between standing, sitting, and looking up.


![The duck on a dark post, seen from the side. It stands with its legs slightly bent and its head level, then folds its hips and knees so its legs fold up in front of its body, stands again, and tilts its head up, with the neck dipping forward a little under the head's weight, before standing again.](videos/05-switch-poses.mp4)

## Holding Isn't Balancing

A joint drive tries to maintain a target angle. But holding all the joint angles does not guarantee balance. The duck can still tip if its weight moves outside the area supported by its feet.

To stay upright, a legged robot needs a controller that continually adjusts its body and feet to maintain balance. The duck uses a walking policy for this, which we'll run in a later module.

For now, a **stand** supports the duck. In simulation, it's a **fixed joint** connecting the trunk to the world. This keeps the trunk in place while the legs and head can still move.

With the trunk supported, we can test the joints, drives, poses, and sensors without a balance controller. The same approach works for other legged robots.

## Put the Duck on a Stand

1. Choose **File > New**.
2. If Isaac Sim asks to save the stage, choose **Don't Save**.

3. Choose **Create > Physics > Physics Scene**.

4. Choose **Create > Physics > Ground Plane**.

5. Choose **File > Save As**.
6. Save the scene as `~/microduck/robot-import/05-poses.usda`, in the same folder as your duck.

7. Choose **File > Add Reference**, select `my_microduck.usda` in the same folder, and click **Add Reference**. Your duck appears at `/World/my_microduck`.

8. In the Stage panel, right-click `my_microduck` and choose **Rename**.
9. Rename it `Duck`. The later scripts look for the duck at `/World/Duck`.

10. With `Duck` selected, find the **Transform** section in the Property panel. If it has no **Translate** row, click **Add Transforms** first.
11. Set **Translate** Z to `0.125`. The duck's feet sit 0.125 m below its trunk in the standing pose, so this height puts them at the floor.

![The Property panel for /World/Duck: Transform > Translate reads 0.0, 0.0, 0.125.](images/05-duck-transform-and-variant.png)

12. In the Stage panel, expand `Duck > Geometry` and select `trunk_base`.

13. Choose **Create > Physics > Joint > Fixed Joint**. With only one body selected, Isaac Sim connects it to the world. The joint appears as `trunk_base/FixedJoint`.

  ![In the Stage panel, the cursor selects trunk_base under Duck > Geometry. Then Create > Physics > Joint > Fixed Joint is chosen, and a FixedJoint prim appears under trunk_base while the duck stays upright.](videos/05-put-the-duck-on-a-stand.mp4)

14. **Predict:** press **Play**. Where does the duck end up this time?

15. Press **Stop**.

16. Choose **File > Save**.

**Check:** when you press Play, the trunk remains fixed at 0.125 m. The legs stay nearly straight and the head stays level. Each joint remains within about 6° of its initial 0° target.

## Hold the Default Pose

1. Choose **Window > Script Editor**.

2. In the Script Editor, choose **File > Open**, select `~/microduck/robot-import/scripts/05_pose_keys.py`, and click **Run** (or press Ctrl+Enter). It prints `Pose 1: stand` and sets the standing-pose targets for all 14 joints.

3. Select `Duck/Physics/left_knee` and find **Target Position** under the angular drive in the Property panel. It reads `-0.28`, in degrees.

4. **Predict:** press **Play**. Will every joint reach its target exactly?

5. Wait a second for the joints to settle, then click in the viewport and press **0**. The Script Editor lists each joint's target angle, actual angle, and error, starting with the largest error.

![With left_knee selected and Target Position reading -0.28 in the Property panel, the cursor presses Play, then clicks in the viewport and presses 0. The duck holds its stand pose and the Script Editor lists each joint's target, actual angle and error, worst first, with the largest errors near 3 degrees.](videos/05-hold-the-pose.mp4)

**Check:** the duck holds its standing pose on the stand. Every joint is within 3° of its target.

Why aren't the joint angles exact? The drives are compliant rather than perfectly rigid. A drive pushes harder as the joint moves farther from its target. Each joint settles where that force balances the load it carries.

## Switch Poses From the Keyboard

The script responds to these keys: **1** stands, **2** sits, **3** looks up, and **0** reports. Each pose key changes the drive targets using the same **Target Position** field you just read on `left_knee`.

1. With the scene still playing, click in the viewport and press **2**.

2. **Predict:** which joints change, and does the duck stay up?

3. Press **0** and read the errors.

4. Press **3**, wait a second, and press **0** again.

5. Press **1** to stand again.

**Check:** the duck stays supported in every pose. When sitting, its hips and knees bend to about 68°, lifting its legs in front of its body. Every joint error stays below 3.5°. When looking up, `neck_pitch` sags past its target, because raising the head shifts its weight forward and makes the neck sag.

![Four side views of the duck on its stand: standing with legs slightly bent; sitting, with its hips and knees folded so the legs come up in front of the body; looking up, with the head tipped back; and looking down at the floor ahead.](images/05-four-poses.jpg)

## Off the Stand

1. Press **Stop**.

2. Select `trunk_base/FixedJoint`.
3. Clear **Joint Enabled** in the Property panel.

4. **Predict:** press **Play**. Do the joints hold the standing pose, and does the duck stay up?

![Side view of the duck on its post with its fixed joint disabled. For a moment it stands in its pose, then the whole body tips forward as one piece, its legs still bent in the standing pose, and lands on its head and shell, face down on the floor beside the post, where it stays. The clip is slowed to a third of real speed.](videos/05-off-the-stand.mp4)

The duck falls forward. Notice that its legs keep their bent standing shape as its body tips forward.

After falling, the duck rests on its head, trunk shell, and the fronts of its legs. This is why we gave its head and body colliders during import, rather than adding colliders only to the soles. Without them, the body would pass through the floor.

The duck's legs kept their shape, so the joints held and the body tipped. Select **Joint Enabled** again and choose **File > Save**. We'll open this scene on the next page, with its stand and the standing pose's targets.

## Practice

### Challenge

Add a "look down" pose on key **4** that points the head camera at the floor 0.5 m ahead of the duck, where we'll place the ball on the next page.

**Pass mark:** with the simulation running, the duck holds the pose on its stand. The report shows `head_pitch` between 33° and 37°, with every other joint within 3° of the standing pose.

:::{dropdown} Reference solution

1. In the Script Editor, open `~/microduck/robot-import/scripts/05_pose_keys.py`, add one line to `POSES` after the `"3"` entry, and save the edited script as `~/microduck/robot-import/scripts/05_pose_keys_mine.py` (**File > Save As**) for the next page:

  ```{code-block} python
  :class: copy-code

  "4": ("look down", {**STAND, "head_pitch": 30.0}),
  ```

2. Run the script again. This replaces the previous keyboard listener.

3. Press **Play**, click in the viewport, press **4**, then press **0**.

`head_pitch` settles at about 35°, 5° past the 30° target, because the head's weight pulls it down.

Why use a 30° target? The head camera is about 0.25 m above the floor. When the head is level, a ball 0.5 m ahead is partly cut off at the bottom of the image.

Tilting the head about 15° farther downward than its standing angle brings the ball closer to the center of the camera view. We'll check this on the next page. A 35° target would produce an actual angle of about 41°, placing the ball in the upper half of the image.

:::

### Check Your Understanding

**Question 1.** A humanoid holds every joint at its target in simulation and still tips over. What's missing, and what would you add to test the rest of the robot in the meantime?

:::{dropdown} Answer

It needs a balance controller. Holding joint angles alone cannot keep the robot's weight over its feet. Connect the torso to the world with a fixed joint so you can test the arms, head, drives, and sensors without falling.

:::

**Question 2.** Your duck on its stand shows `knee` 12° from its target while every other joint is within 3°. What do you check first, and why not the stand?

:::{dropdown} Answer

Check the knee's drive stiffness, damping, and target position. Also check whether it reaches a joint limit or contacts another part of the leg. A large error in just one joint suggests a drive or contact problem rather than a problem with the stand, which supports the entire trunk.

:::

## Key Takeaways

- A fixed joint between the trunk and the world supports the duck while you test its joints, poses, and sensors.

- To diagnose a fall, compare actual joint angles with their targets. If the joints held, investigate balance.

- Compliant drives can settle away from their targets under load. Check the errors before relying on a pose.

## Go Further

- Try halving the knee drive's **Stiffness** and pressing **0**. The knee error roughly doubles, while the other errors remain unchanged.

If something goes wrong, start from the milestone `~/microduck/robot-import/building-05-end.usda`. Open it. It includes the stand, standing-pose targets, ground, lights, and a thin visible post marking where the stand is.
