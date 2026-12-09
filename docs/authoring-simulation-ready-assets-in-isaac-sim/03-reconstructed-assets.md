---
pager-prev: 02-sensor-assets
pager-next: 03c-optional-scanning-your-own
---

# Reconstructed Assets

```{raw} html
:file: ../_includes/module-types/lecture.html
```

The toys in our playroom came from asset libraries. Someone else made their 3D assets, so we could bring them straight into Isaac Sim.

But what if we want to add something that doesn't have a 3D asset? Maybe a child wants the duck to play with their favorite soft ball, the one with the faded stripe. Or maybe we want the playroom to look like a real room in someone's home. Neither exists in our asset library.

We can create these assets by capturing the real objects or spaces with cameras. Instead of building everything by hand, we use photos or video to reconstruct them in 3D.

This lesson explains how reconstruction works, what different methods produce, and how to prepare the results for simulation. There are no hands-on steps here. If you'd like to try reconstruction yourself, the [Scanning Your Own](03c-optional-scanning-your-own.md) lesson walks through the process.

**Predict:** Suppose you record the entire playroom with your phone and reconstruct it as a 3D scene. Could the duck kick the ball captured in that scene?

:::{dropdown} Answer

Not yet. The reconstructed scene might look realistic, but its visual representation doesn't necessarily provide collision surfaces. The ball also isn't a separate physics object that the duck can kick. We'd need additional geometry and physics properties to make that interaction possible.

:::

## What You Need for This Lesson

- Have the ball from [Testing Props](01b-testing-props.md) in mind. We'll compare a reconstructed ball with the one you prepared in that lesson.
- No downloads are needed. This lesson introduces the reconstruction methods and explains how they fit into our playroom. The scanning lesson covers the tools you'll need for hands-on work.

## Reconstruction Methods

A **reconstructed asset** is a 3D representation created from photos, video, or other captures of a real object or place, rather than built entirely by hand.

Isaac Sim documents two main approaches:

- **Object reconstruction** creates a textured 3D mesh of an individual object, such as a ball or toy.
- **NuRec** reconstructs a larger environment, such as a room, using a neural representation.

We'll also consider a third approach: using a frontier AI model to generate a 3D asset from photos.

Each approach produces a different kind of result. That matters because an asset that looks convincing in the camera might not be ready for the duck to interact with physically.

### Object Reconstruction

**Object reconstruction** turns images of a real object into a textured 3D mesh.

A great example of this is the NVIDIA 3D Object Reconstruction software. The tool takes video from a stereo camera, which captures two synchronized views: one from the left camera and one from the right.

To capture an object, we can move the camera around it or rotate the object in front of the camera. Either way, the tool needs views from different angles to reconstruct its shape.

Here's how those images become a mesh:

1. The tool estimates depth from each pair of stereo images.
2. It separates the object from its background.
3. It tracks the camera's position and movement across frames.
4. It combines the views to reconstruct the object's surface.
5. It uses the captured images to create a texture for the mesh.

The result is a textured mesh that we can export to USD, just like the other 3D assets in our playroom.

That's useful because a mesh can be prepared for physics simulation. The reconstruction doesn't automatically include a collider, physics material, mass, or semantic label. But we can add those properties using the same steps we followed for the ball.

Once we've added and validated them, the reconstructed object can behave like any other prop in Isaac Sim.

### NuRec

Object reconstruction works well for individual props. But what if we want to capture an entire room?


[NuRec](https://docs.nvidia.com/nurec/) is an NVIDIA technology that uses images of a real environment to create a scene that Omniverse can render. Instead of building the scene from conventional polygon meshes, it represents the environment using **Gaussian splats**.

Think of Gaussian splats as thousands or millions of small, translucent, colored blobs. When rendered together, they reproduce the captured environment with a photo-like appearance.

Isaac Sim can render these splats alongside ordinary 3D meshes. That means we can place our duck in front of a reconstructed room and see both in the same scene.

![The Cream duck stands on the gray floor of a reconstructed warehouse, with a blue ball in front of it. A cardboard box, a blue cart and purple crates fill the background](images/03-nurec-duck-in-the-room.jpg)

You'll see this in action on the [Loading a NuRec Room](03d-optional-loading-a-nurec-room.md) page, where we place the duck in a reconstructed environment.

There's an important limitation, though: **Gaussian splats provide a visual representation, not collision geometry.**

Unlike a mesh, a Gaussian-splat scene doesn't provide the surfaces the physics engine needs to calculate collisions.


To prevent that, we need to add ordinary collision geometry wherever physical interaction is required. For example, we can place a ground plane (that has colliders) beneath the reconstructed floor so the duck has something to stand on.

We then align that geometry with the visible scene by hand.

NuRec gives us the appearance of the room. We provide the collision surfaces the robot needs to interact with it.

### Photos and a Frontier Model

There's another way to create an asset from real-world images: give photos of an object or place to a **frontier AI model** and ask it to generate a 3D asset.

A frontier model is an advanced, general-purpose AI model. Here, we use one to generate 3D content from visual input rather than reconstructing it through the stereo-camera workflow.

The generated asset still needs preparation before we can use it in simulation.

We'd first measure the real object and check whether the generated asset has the correct dimensions. Then we'd add the required physics properties, including a collider and mass, and run the same validation and drop tests we used for our ball.

The important point is that generating a 3D asset doesn't automatically make it simulation-ready. Regardless of how the geometry was created, we still need to check that it represents the real object accurately enough for our task.

## Comparing the Routes

The two documented reconstruction methods differ in what they capture, what they produce, and how much additional work is needed before simulation.

| | Object reconstruction | NuRec |
| --- | --- | --- |
| What we capture | One object using a stereo camera | A room or larger area using photos or video |
| Output | A textured mesh exported to USD | A Gaussian-splat scene in USD |
| Physics | Can use a collider, physics material, and mass like any other mesh | Has no built-in collision; requires separate collision geometry |
| Lighting | The texture preserves captured colors, while scene lights shade the mesh | Lighting is baked into the splats |
| Scale | Derived from stereo-camera calibration; should be checked against the real object | Real-world scale isn't guaranteed; may require manual alignment |
| Effort | Requires a careful capture and substantial GPU processing | Requires capturing the environment, potentially with a phone, followed by a training run |

```{figure} images/03-reconstruction-routes.svg
:alt: Three rows, each running left to right from what we capture, to the tool or method, to the output, to the physics it takes and where it fits in the playroom. Object Reconstruction starts with stereo video of one object, a left and a right image at the same instant. NVIDIA 3D Object Reconstruction fits one surface to all the views and bakes the photos on as texture. The output is a textured mesh exported to USD, the same kind of geometry as the playroom's toys. It takes a collider, physics material, mass and label like any prop, and fits a ball or toy the duck bumps into. NuRec starts with photos or video of a room or an area. NuRec, neural reconstruction, runs a training run on the photos. The output is a Gaussian-splat scene in USD, made of small, translucent, colored blobs with no surface. It has no physics, so we add separate collision geometry, and it fits what the duck never touches, such as the room beyond the play mat. Photos and a Frontier Model starts with photos of an object or a place. A frontier AI model, one of the newest general-purpose models, generates a 3D model. It needs a collider and a mass after we check its scale against the real thing, and gets the same checks as a reconstructed object.
:width: 100%

The best reconstruction method depends on how the duck will use the asset: does it need to touch it, or only see it?
```

For the duck, the distinction is straightforward.

If it needs to kick or bump into an object, we need geometry that supports collisions and other physics properties. If we only need the surroundings to look realistic through its camera, NuRec can provide that appearance without requiring us to build the entire room.

Whichever method we choose, we also need to check the scale.

A reconstructed ball that's slightly too large might look acceptable at first, but its collider would also be too large. The duck's foot would contact it sooner than it would contact the real ball.

The size difference also affects perception. A detector trained on images of an oversized ball would see an object that appears larger than the one the real duck encounters.

That's why we measure reconstructed objects before using them for physics or training data.

## Finishing a Scanned Mesh

```{figure} images/03-finishing-a-scan.svg
:alt: A chain of seven steps in two rows, headed by the note that a fresh reconstruction has shape and texture but no rigid body and no collider. The first row has four steps. Step 1, scale to size: measure the real ball and scale the mesh with one factor on all three axes. Step 2, collider: a rigid body for gravity to act on and a collider to touch. Step 3, physics material, as for the ball in Traditional Assets. Step 4, mass, from a kitchen scale, as for the ball. An arrow wraps to the second row. Step 5, label: a ball label, as for the ball. Step 6, validate: the same Props validation and drop test as the ball. Step 7, check the look: neither check looks at appearance, so we compare the mesh with a photo of the real ball from the same angle. A dashed note explains that a reconstruction can blur a printed pattern or a shiny surface. A footer says the scale goes on the mesh, so the asset's root stays free of stray transforms.
:width: 100%

Preparing a reconstructed ball follows the same process as preparing the ball, with two extra checks: its size and its appearance.
```

## Assets in the Playroom

Now that we've seen the available methods, which one should we use for each part of our playroom?

For objects the duck needs to interact with, such as a ball or toy, **object reconstruction** is a good choice. It produces a mesh that we can equip with the collider, physics material, mass, and label needed for simulation.

For the surrounding environment, **NuRec** may be more useful. We could capture a real living room and use it as the backdrop behind the play mat. The duck's head camera would then see realistic furniture, walls, and shelves without requiring us to build each one.

We'd still add separate collision geometry wherever the duck needs to walk or interact with the environment.

A 3D asset generated by a frontier AI model is another option. We'd prepare it much like a reconstructed mesh, beginning with a scale check and then adding the necessary physics properties.

Some objects could come from more than one source.

Take our ball, for example. The ball we made by hand gives us precise control over its diameter, shape, and colors. A reconstructed ball captures the real object's appearance, including its faded stripe and signs of wear, but its accuracy depends on the quality of the capture.

Neither approach is always better. The right choice depends on what we need the asset to do and how closely it needs to match the real world.

## Practice

### Check Your Understanding

We want to add two things to the playroom:

- A child's favorite soft ball, which the duck needs to kick.
- A reconstruction of the child's real living room, so the duck's head-camera images look like they were captured in a home.

Which reconstruction method would you choose for each, and why?

:::{dropdown} Answer

**For the ball, use object reconstruction.** The duck needs to kick it, so we need a mesh that can have a collider, physics material, and mass. We'd also measure the real ball and check that the reconstructed mesh has the correct diameter.

**For the room, use NuRec.** It can recreate the room's appearance from photos or video, making the head-camera images look more realistic.

Because Gaussian splats don't provide collision geometry, we'd add separate colliders anywhere the duck needs physical support or interaction. We'd start by placing a ground plane beneath the reconstructed floor.

:::

A teammate reconstructs a ball but skips the scale check. The resulting mesh is 8% larger than the real ball.

They weigh the real ball, assign that mass to the reconstructed asset, and run Props validation and the drop test. Both tests pass.

**What's still wrong with the asset, and why didn't those tests catch the problem?**

:::{dropdown} Answer

The mass is correct because the teammate entered the measured value directly. It wasn't calculated from the mesh's oversized volume.

The problem is the geometry. Because the collider follows the mesh, it's also 8% too large. The duck's foot will contact the simulated ball sooner than it would contact the real one, and the ball will appear larger in the camera.

Props validation checks that the required physics properties exist. The drop test checks whether the ball behaves correctly under gravity and collision. Neither compares the mesh's dimensions with the real object.

The ball can pass both tests while still being the wrong size. A measurement against the real ball is needed to catch that error.

:::

### Apply What You Learned

A teammate suggests a shortcut:

"Why reconstruct the ball separately? We could capture the whole playroom with NuRec, including the ball. Then we'd get everything at once."

Write two or three sentences explaining why this wouldn't work for a ball the duck needs to kick. What would happen when the duck tried to interact with it, and what would you use instead?

:::{dropdown} {octicon}`dependabot` Agent Tutor Prompt

Copy this prompt and include your answer:

> Review my answer to this question: A teammate suggests capturing the whole playroom with NuRec, ball included, instead of reconstructing the ball on its own as a mesh. Explain what a walking robot would run into when it tried to kick that ball, and what you'd need instead.
>
> My answer: [paste your answer here].
>
> Check whether I explained that a NuRec scene is made of Gaussian splats, which render but have no collision, so the ball can't be kicked, moved, or given a mass, and that it isn't a separate object from the floor around it. Check whether I named object reconstruction, a textured mesh of the ball alone that takes a collider, physics material, and mass, as what's needed. Ask for missing context rather than assuming it. Identify what I explained well, point out one gap or misconception, and ask a follow-up question that helps me improve my answer. Let me revise it before supplying a complete answer.

:::

## Key Takeaways

- **Use object reconstruction for props the duck needs to touch.** It produces a textured mesh that we can prepare with a collider, physics material, mass, and label.
- **Use NuRec for realistic surroundings.** Gaussian splats reproduce the appearance of a captured environment, but they don't provide collision geometry. Add separate colliders wherever physical interaction is needed.
- **Check the size and appearance of reconstructed assets.** A reconstruction can pass physics validation while still differing from the real object, affecting both robot interactions and perception training.

## Go Further

Want to try reconstruction yourself? The [Scanning Your Own](03c-optional-scanning-your-own.md) lesson explores three possibilities: generating a 3D asset from photos with an AI agent, reconstructing a toy with a stereo camera, and capturing your own room as a backdrop.

:::{toctree}
:hidden:

03c-optional-scanning-your-own
:::
