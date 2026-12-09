---
orphan: true
---

# Leveraging ROS 2 and Hardware-in-the-Loop in Isaac Sim

:::{card}
Welcome to the optional *Leveraging ROS 2 and Hardware-in-the-Loop in Isaac Sim* module. We'll move the duck's robot software onto an NVIDIA Jetson, and Isaac Sim will keep simulating the playroom.
:::

In the software-in-the-loop (SIL) module, our ball game passed on the workstation with the detector in the loop. That machine has a desktop GPU and CPU to spare.

A robot can't carry a desktop, so we still don't know whether the same software keeps up on a smaller computer. Can the detector keep pace with the camera, and can the runner still hold 50 Hz?

**Hardware-in-the-loop (HIL)** answers those questions by running the three robot nodes (`perception`, `ball_game`, `policy_runner`) on a Jetson. Isaac Sim and the test tools stay on the workstation, and ROS 2 carries every message across an Ethernet cable. The nodes themselves are unchanged, so only where they run and the network between them is new.

Hover or tap each part of the setup to see what it does.

````{only} html

```{raw} html
<figure>
  <iframe class="interactive-learning-diagram" src="../_static/interactive/hil-loop.html" title="Hardware-in-the-loop setup: hover or tap the workstation, the Jetson's three nodes or the network to see what each does" loading="lazy" style="display:block; width:100%; height:306px; border:0;"></iframe>
  <figcaption>The hardware-in-the-loop setup: the simulated duck on the workstation, its software on the Jetson.</figcaption>
</figure>
```

````

````{only} not html

```{figure} images/hil-loop.svg
:alt: Diagram. Left, a workstation runs Isaac Sim (playroom, duck, ball, person, paced to real time) and the test tools, which read ground truth. Right, an NVIDIA Jetson runs the three robot nodes, perception on the GPU, ball_game and policy_runner on the CPU. Between them, one ROS 2 network over Ethernet with the same ROS_DOMAIN_ID: the clock, IMU, joint states, head-camera image and TF go to the Jetson; joint commands come back.
:width: 100%

The hardware-in-the-loop setup: the simulated duck on the workstation, its software on the Jetson.
```

````

**In this module, you will:**

- **Choose a Jetson:** size each node's needs and match them to a module.
- **Set up the Jetson:** JetPack, Isaac ROS and one ROS 2 network with the workstation.
- **Run the duck's software on the Jetson:** the same launch, the same seeds, and a side-by-side table with SIL.

```{learning-objectives}
- Deploy the duck's robot software on an NVIDIA Jetson that shares one ROS 2 network with the simulated duck in Isaac Sim.
- Compare the Jetson run's timing and ball-game results with the software-in-the-loop run, and judge which software-in-the-loop results still hold on the real computer.
```
