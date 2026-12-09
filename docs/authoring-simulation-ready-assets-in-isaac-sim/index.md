# Authoring Simulation-Ready Assets in Isaac Sim

Most 3D assets are designed to look realistic, not to behave realistically. They contain geometry and textures, but often lack the information a physics simulator needs.

For example, a 3D ball might look convincing in Isaac Sim, but that doesn't mean it will roll or bounce correctly. The simulator needs to know its mass, collision shape, and how its surface interacts with other objects.

**SimReady** is an OpenUSD framework that defines what a 3D asset needs to work in physical AI simulations. It covers the properties and structure required by different simulation workflows, helping teams create assets that can be validated and reused across supported tools.

SimReady covers four main areas:

- **Physics.** How an object moves and interacts with its surroundings, including rigid body settings, collision shapes, mass, and inertia.
- **Materials.** How a surface looks and behaves, including properties such as friction.
- **Semantics.** Labels that identify objects for tasks such as generating ground-truth data.
- **Metadata and structure.** Information such as units, required USD attributes, and how an asset is organized.

To see SimReady assets for yourself, browse [SimReady Central](https://huggingface.co/spaces/nvidia/simready-central), an open library of simulation-ready assets.

````{only} html

```{raw} html
<figure>
  <iframe src="https://nvidia-simready-central.hf.space/" title="SimReady Central: a searchable library of simulation-ready OpenUSD assets" loading="lazy" sandbox="allow-scripts allow-same-origin allow-forms allow-popups allow-popups-to-escape-sandbox" referrerpolicy="no-referrer" style="display:block; width:100%; height:720px; border:1px solid var(--pst-color-border, #ccc);"></iframe>
  <figcaption><a href="https://huggingface.co/spaces/nvidia/simready-central" target="_blank" rel="noopener">Open SimReady Central in a new tab</a></figcaption>
</figure>
```

````

An asset can pass SimReady validation without behaving correctly. Validation checks whether the required properties are present and properly defined, but it doesn't guarantee that their values are accurate. For more information, see the NVIDIA [SimReady glossary](https://www.nvidia.com/en-us/glossary/simready/).

In this module, you'll work with three types of assets. Hover or tap each one.

````{only} html

```{raw} html
<figure>
  <iframe class="interactive-learning-diagram" src="../_static/interactive/authoring-asset-sources.html" title="The three asset sources for the playroom: hover or tap traditional, sensor or reconstructed assets, or the playroom, to explore them" loading="lazy" style="display:block; width:100%; height:334px; border:0;"></iframe>
  <figcaption>The playroom combines traditional, sensor, and reconstructed assets into one scene.</figcaption>
</figure>
```

````

````{only} not html

- **Traditional assets.** 3D objects created in modeling tools or downloaded from asset libraries. They usually have geometry and visual materials, but may need additional physics properties, collision shapes, or semantic labels before they're ready for simulation.
- **Sensor assets.** USD files containing configured sensors, such as cameras. They store the settings a simulator needs to reproduce the sensor's behavior.
- **Reconstructed assets.** Objects or environments recreated from photos or scans. These can closely match the real world in shape and appearance, but their geometry often needs additional preparation before it can be used in simulation.

```{figure} images/00-asset-sources.svg
:alt: Three columns feed one box. The first column, Traditional Assets, holds objects made in a 3D tool or from SimReady files, such as the ball, basket and toys, covered in Traditional Assets and Testing Props. The second, Sensor Assets, is a reusable USD file holding a configured sensor, the duck's head camera built from its spec, covered in Sensor Assets. The third, Reconstructed Assets, is made from captures of a real object or place, photos or scans, covered in Reconstructed Assets. An arrow from each column leads to one box at the bottom, The playroom, assembled in Assembling the Playroom with the duck.
:width: 100%

The playroom combines traditional, sensor, and reconstructed assets into one scene.
```

````

You'll prepare assets from these different sources, then bring them together to build the duck's playroom.

```{figure} images/05-duck-eye-view.jpg
:alt: The finished playroom from just behind the duck, at floor level. The cream-and-orange duck stands on the pastel foam play mat beside the blue 12 cm ball. Across the mat a woman in a purple vest and jeans stands in front of an alphabet poster, with a floor lamp and a white chair to the right and toys at the edges of the mat.
:width: 100%

The finished playroom, assembled from all three types of assets.
```

```{learning-objectives}
- Identify the different types of simulation assets and what each needs to be simulation-ready.
- Create simulation-ready assets from traditional 3D models and sensor configurations.
- Validate assets against specifications and test how they behave in simulation.
- Combine authored assets into a complete simulation scene.
```

:::{toctree}
:maxdepth: 2
:hidden:

Overview <self>
00-before-you-start
01-traditional-assets
02-sensor-assets
03-reconstructed-assets
03d-optional-loading-a-nurec-room
04-assembling-the-playroom
05-conclusion
:::
