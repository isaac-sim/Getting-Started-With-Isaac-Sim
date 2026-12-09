---
pager-prev: 02-connecting-the-duck-to-ros-2
pager-next: 06-testing-the-policy-itself
---

# Walking With a Learned Policy

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

The Microduck walks using a **[learned policy](https://docs.nvidia.com/learning/physical-ai/getting-started-with-isaac-lab/latest/index.html)**: a neural network that turns sensor readings and movement commands into joint targets. To keep the duck moving, the simulation provides updated observations every 20 ms (50 times per second).

**Predict:** What information does the policy need at each update?

:::{dropdown} Answer
It needs the body's orientation and rotation rate, joint positions and velocities, its previous action, and the current movement command.
:::

![The colored Microduck walks steadily forward across the blue rug and onto the play mat, past the toys, without falling; the duck reaches the person's feet near the end; a caption reads policy_runner over ROS 2, forward 0.25 m/s](videos/03-walk-0.25.mp4)

In this lesson, you'll run the course's walking policy, `duck_walk.onnx`, from a ROS 2 node outside Isaac Sim. You'll start with `sil-02-ros.usda`, then test how well the duck responds to different movement commands.

## From Observations to Joint Targets

A **policy** maps observations to joint position targets. Every 20 ms of simulation time, the duck's policy receives IMU readings, joint positions and velocities, the previous action, and a movement command.

The course provides policies as **ONNX** files, a portable format for neural networks. Each file contains a small multilayer perceptron (MLP), a network made of fully connected layers.

The policy receives **61 inputs**:

| Input | Count | What it describes |
| --- | ---: | --- |
| Angular velocity | 3 | How quickly the body rotates |
| Projected gravity | 3 | The direction of gravity in the body's frame, indicating its tilt |
| Joint positions | 14 | Current joint angles |
| Joint velocities | 14 | How quickly the joints move |
| Previous actions | 14 | Targets chosen in the previous update |
| Commands | 13 | Twist (3), head pose (4), and body pose (6) |

The **twist** specifies forward speed, sideways speed, and turn rate. For this lesson, the runner keeps the head-pose and body-pose commands at zero.

The policy produces **14 joint position targets**, arranged in the joint order defined by the policy file.

```{figure} images/03-observation-vector.svg
:alt: A bar showing the policy's 61 inputs: angular velocity 3, projected gravity 3, joint positions 14, joint velocities 14, previous actions 14, and commands 13. A 512-256-128 MLP in an ONNX file produces 14 joint position targets every 20 ms.
:width: 100%

Where the 61 policy inputs come from and how they become 14 joint targets.
```

The policy was trained for specific servos. To reproduce their behavior in simulation, the duck uses proportional-derivative (**PD**) joint drives with gains based on **BAM**, Rhoban's model of the XL330 servos. If the simulated drives respond differently from the real servos, the same targets may produce different movements.

The course policy, `duck_walk.onnx`, can stand upright, walk, and turn in place. It was fine-tuned from Isaac Lab's pretrained Microduck checkpoint and retrained in PhysX, with the same 61-input layout. To train a walking policy of your own, follow *Train a Microduck* in the [Getting Started with Isaac Lab](https://docs.nvidia.com/learning/physical-ai/getting-started-with-isaac-lab/latest/index.html) learning path.

A policy always meets some mismatch between the simulation it trained in and the one that runs it, and the real duck adds more. We test those gaps one at a time.

## Inspect the Policy File

Policy files include metadata such as joint names and default joint angles. Inspect this information before running a policy.

1. Open the **Isaac ROS** terminal in the course folder.
2. Run:

   ```{code-block} bash
   :class: copy-code run-code

   python3 inspect_policy.py duck_walk.onnx
   ```

**Check:** The script reports 61 inputs, 14 outputs, and the joint names in the order expected by the policy.

The output is shown below.

```{code-block} text
:class: terminal-output

learner@workstation:~/microduck/sil$ python3 inspect_policy.py duck_walk.onnx
policy file: duck_walk.onnx
input   obs      [1, 61]  -> 61 inputs
output  actions  [1, 14]  -> 14 outputs
observation groups: base_ang_vel, projected_gravity, joint_pos, joint_vel(delayed 1 control step), actions, command, head_command, body_command
command groups:     (not stored)
joint velocity delay (steps): 1
joint names in policy order (14):
   0 left_hip_yaw      default +0.000 rad
   1 left_hip_roll     default -0.087 rad
   2 left_hip_pitch    default -0.458 rad
   3 left_knee         default -0.005 rad
   4 left_ankle        default +0.453 rad
   5 neck_pitch        default +0.349 rad
   6 head_pitch        default +0.349 rad
   7 head_yaw          default +0.000 rad
   8 head_roll         default +0.000 rad
   9 right_hip_yaw     default +0.000 rad
  10 right_hip_roll    default +0.087 rad
  11 right_hip_pitch   default +0.458 rad
  12 right_knee        default +0.005 rad
  13 right_ankle       default -0.453 rad
```

## Understand the Command Range

A policy may not respond to every command you give it. Its behavior depends on what it learned during training, so we check the commands we plan to use.

We'll evaluate forward walking with a **30% tolerance**: a test passes when the measured forward speed is within 30% of the commanded speed.

These results come from 30-second forward walks in Isaac Sim through the ROS 2 runner, with the velocity delay set to 0 and 1. Each seed starts from a slightly different pose. "Upright" counts walks that did not fall. "Median speed" is the median forward speed of the upright walks, after the first 5 seconds.

```{include} ../_includes/tables/03-command-range.md
```

The walker follows the commands we plan to use. Its measured speed falls a little short of the command, and the shortfall stays inside the tolerance. Past the speeds the walker was trained on, the pattern changes: some walks fall, and with `vel_delay` 0 some walks turn around instead of going forward. The speed column for those rows is not a walking speed.

## How the Policy Runner Works

The policy needs a program to connect it to the simulated duck. That program is the **policy runner**, a ROS 2 node outside Isaac Sim. It reads sensor data, evaluates the policy, and publishes joint commands.

In this course, `policy_runner` is implemented in `microduck_runner.py`. It subscribes to `/imu`, `/joint_states`, `/cmd_vel`, and `/policy_select`, then publishes named joint targets on `/joint_command` whenever it receives a `/joint_states` message.

Because the policy file is a parameter, you can switch policies without changing the runner's code.

The runner can also walk without an external velocity publisher. Its `vx` parameter sets the forward speed. In this mode, it tries to maintain the duck's starting heading, correcting any unwanted turn. The `heading_hold` parameter controls the strength of this correction: the default is `1.0`, and `0` disables it.

When a `/cmd_vel` message arrives, that command takes priority over the built-in forward-speed and heading-hold behavior.

## Walk the Duck

The duck cannot stand unsupported without its controller. **Start the runner before pressing Play** in Isaac Sim.

1. Open `sil-02-ros.usda` in Isaac Sim. Leave the simulation stopped.
2. In the **Isaac ROS** terminal, go to the course folder and start the runner with a forward speed of zero:

   ```{code-block} bash
   :class: copy-code run-code

   ros2 run duck_demo microduck_runner --ros-args -p use_sim_time:=true \
     -p policy:=duck_walk.onnx -p vel_delay:=1 -p vx:=0.0
   ```

3. Press **Play**.

**Check:** Run `ros2 topic hz /joint_command` in the ROS terminal to check that joint commands are being published regularly. The duck should stay standing upright and still for 30 seconds.

To inspect its height, run:

```{code-block} bash
:class: copy-code run-code

ros2 run tf2_ros tf2_echo world trunk_base
```

The `z` value stays steady while the duck stands.

Now try walking forward:

4. Stop the simulation.
5. Press **Ctrl+C** to stop the runner.
6. Restart the same command, changing `-p vx:=0.0` to `-p vx:=0.25`.
7. Press **Play**.

**Check:** The duck should walk forward without falling, at a speed within the 30% tolerance of the command, until it reaches the far wall of the playroom and stops against it. Compare its speed with the `0.25` rows of the table above. The runner has no obstacle avoidance, so the duck does not stop for the person.

You can also send steering commands from a terminal. For example, publish a forward command at 10 Hz:

```{code-block} bash
:class: copy-code run-code

ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.25}}"
```

When the runner receives `/cmd_vel`, it stops using heading hold. If no new command arrives for **0.5 seconds**, it sets the velocity command to zero.

## Test the Policy's Limits

Next, change one setting at a time to see what makes walking less reliable. Restart the runner for each test.

1. **Increase the speed:** Set `-p vx:=0.6`. This is faster than the walker was trained to follow, so the duck may fall.
2. **Remove the velocity delay:** Set `-p vel_delay:=0`. This changes the timing of joint-velocity observations. The policy expects them to be delayed by one step. At moderate speeds the duck still walks, with a slightly different speed. Try it together with a fast command such as `-p vx:=0.5` and compare with the table.
3. **Start the simulation too early:** Press **Play** before starting the runner. Without active joint control, the duck falls in about a second.

The chart shows example results for the speed test: how many of the 30-second forward walks stayed upright at each speed command, over ROS 2 with `vel_delay:=1`. Each run began from a slightly different pose, so your counts may differ.

```{raw} html
:file: ../_includes/charts/03-walks-by-speed.html
```

## Practice

### Challenge

Find how fast we can command the duck before walks start failing. Raise the forward speed in steps of 0.05 m/s, and run several 30-second walks at each speed. Note the speed where the first fall appears and what the falls look like.

### Check Your Understanding

1. Before testing a new walking policy, what should you inspect or verify?
2. Why might a policy that worked during training fail in your simulation? Give one example involving the simulated robot and one involving movement commands.

## Key Takeaways

- **Test the command range first.** Check which forward speeds and turn rates a policy can follow before using it in a larger behavior.
- **Start the controller before the simulation.** A robot that cannot stand on its own needs active joint control as soon as simulation begins.

## Go Further

Train your own walking policy in [Getting Started with Isaac Lab](https://isaac-sim.github.io/IsaacLab/main/source/setup/quickstart.html). Load it through the runner's `policy` parameter, then compare its measured walking speeds using the same 30% tolerance.
