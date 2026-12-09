---
pager-prev: O3-cosmos-new-appearance-from-the-same-labels
pager-next: O5-how-close-is-the-sim-camera
---

# Related: NuRec Rooms

```{raw} html
:file: ../_includes/module-types/lecture.html
```

NuRec turns captured images of a real place into a scene that Isaac Sim can render. The result is a room we can look around in, with the clutter and textures of the real place.

For synthetic data, a NuRec room can give us real-looking backgrounds behind labeled objects. We place simulated balls in front of the reconstruction and keep their exact labels. The room supplies the background that a vision or perception model sees.

![The Cream duck stands on the gray floor of a reconstructed warehouse, with a ball in front of it. A cardboard box, a blue cart and purple crates fill the background](../authoring-simulation-ready-assets-in-isaac-sim/images/03-nurec-duck-in-the-room.jpg)

:::{admonition} Editor's note
:class: note
NuRec scenes are built for vision. They reconstruct how a real place looks, which is what perception algorithms train and test on. They aren't necessarily physics-interactable: a scanned floor has no collision, so a ball or a duck would fall straight through it. That's why we start from a standard ground plane and let the scan provide the look.
:::

To load a NuRec room yourself, see the optional Authoring lesson [Loading a NuRec Room](../authoring-simulation-ready-assets-in-isaac-sim/03d-optional-loading-a-nurec-room.md). For more detail, see these pages:

- [NuRec assets](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/assets/usd_assets_nurec.html) in the Isaac Sim documentation
- [NuRec sample scenes](https://huggingface.co/datasets/nvidia/PhysicalAI-Robotics-NuRec) from NVIDIA on Hugging Face
