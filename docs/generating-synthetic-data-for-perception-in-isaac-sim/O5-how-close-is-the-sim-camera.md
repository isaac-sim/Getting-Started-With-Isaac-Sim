---
pager-prev: O2-nurec-in-a-data-run
pager-next: O6-walking-people
---

# How Close Is the Sim Camera?

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

This whole page is optional.

On this page we read the sim camera's field of view, add noise to the held-out frames and score the duck's detector on them. Then we decide whether either gap needs fixing, and we render the noise into the training frames to see how much that recovers. Field of view sets how many pixels a ball covers, and noise sets whether faint balls are still found.

The head camera in the sim stands in for the real camera module. Its 1280×720 image has no noise. A real low-cost camera module typically adds noise and exposure changes, and its lens distorts the picture. Our datasets render the sim camera at half the width and height, 640×360, with the same 62° horizontal field of view.

**Predict:** How much recall does the duck's detector lose on noisy copies of the held-out frames?

:::{dropdown} Answer
Faint grain costs little, and heavy grain costs about a seventh of the balls. Score on Noisy Copies below measures it.
:::

## Read the Sim Camera's Settings

1. Open `~/microduck/synthetic-data/milestones/sdg-00-start.usda`.
2. Select the `Camera` prim under `head_camera` in the Stage tree. The full path is in [Before You Start](00-before-you-start.md).
3. Open the **Camera** section of the Property panel and read the focal length and the two apertures, in mm. Focal length and aperture together set the field of view, which sets how many pixels a ball covers. The aperture here is the sensor's width or height in mm. The panel's separate fStop field is the lens f-stop. The resolution is set by the render product, 1280×720.

   ![The head camera selected in Isaac Sim, with its Property panel open on the Camera section: (1) Focal Length 17.437 mm, (2) Horizontal Aperture 20.955 mm, (3) Vertical Aperture 11.787 mm](images/O5-camera-properties.png)

4. Work out the field of view from these values. The horizontal field of view comes from the horizontal aperture and the focal length, and the vertical one uses the vertical aperture in the same way:

   ```text
   field of view = 2 · atan(aperture / (2 · focal length))
   ```

   This gives the same 62° horizontal angle, so the vertical angle is the new number here.

**Check:** The horizontal field of view computes to 62.0°. The vertical comes out at 37.3°.

```text
horizontal: 2 · atan(20.955 / (2 · 17.437)) = 62.0°
vertical:   2 · atan(11.787 / (2 · 17.437)) = 37.3°
```

The 62° field of view and the IMX219 sensor come from Pollen's published code. The final module spec is not out yet, so the lens and the noise level are still open. Pollen lists the camera spec as provisional, which is why the course uses a stand-in.

## Score on Noisy Copies

1. Add sensor noise to the held-out frames:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/microduck/synthetic-data
   venv/bin/python scripts/add_noise.py --data datasets/held_out --sigma 4 8 16
   ```

   It writes `datasets/held_out_noise4`, `held_out_noise8` and `held_out_noise16`. Sigma is the noise's spread in 8-bit levels. The script adds zero-mean Gaussian noise to every pixel and channel, clips the result to 0–255 and copies the labels unchanged, since noise moves no object. We picked 4, 8 and 16 as faint, moderate and heavy grain.

2. Score the duck's detector on the clean frames and the noisy copies:

   ```{code-block} bash
   :class: copy-code run-code

   venv/bin/python scripts/evaluate.py --data datasets/held_out datasets/held_out_noise4 datasets/held_out_noise8 datasets/held_out_noise16 --model duck=models/duck_ball_person.onnx
   ```

   The `duck=` part names the duck's detector `duck` in the printout. `evaluate.py` prints one line per set with the ball recall and precision, then the person's.

![One held-out frame at sigma 0, 4, 8 and 16 with the duck's detector's boxes. The grain grows from panel to panel; the detector boxes both balls up to sigma 8, and at sigma 16 one of the balls is outlined in red as missed](images/O5-noise-strip.jpg)

**Check:** Your printout should match this table, which shows recall and precision for the duck's detector at each noise level:

| Sigma | Ball recall | Ball precision | Person recall |
| ---: | ---: | ---: | ---: |
| 0 (clean) | 0.92 | 0.97 | 0.99 |
| 4 | 0.91 | 0.98 | 0.97 |
| 8 | 0.88 | 0.98 | 0.94 |
| 16 | 0.79 | 0.98 | 0.92 |

Ball precision stays flat, and person recall falls less than ball recall.

Noise makes the detector go quiet. It misses balls and hardly invents any, so precision holds while recall drops. Faint grain costs little, and heavy grain costs about a seventh of the balls.

## Decide Whether the Gap Matters

The answer depends on how grainy the real module is. At faint grain (sigma 4) the detector loses 2 points. That is within the noise of a 200-frame set, so we'd change nothing.

At heavy grain (sigma 16) it loses about a seventh of the balls. If the real module looks that grainy in a dim room, we'd put the noise into the rendered training frames, which Make the Sim Camera Match below does, or capture real frames to check. Measuring the real module's noise in the playroom's light tells us which case we're in.

:::{dropdown} How to measure the module's noise
Point the fixed camera at a static, evenly lit scene, such as a gray card. Lock the exposure, record a few dozen frames and convert them to 8-bit values. Compute the standard deviation of each pixel across the frames, then average it over the image. That number is the real module's sigma, and we compare it with 4, 8 and 16.
:::

## Make the Sim Camera Match

The second lever is to make the sim closer to real. We add the noise in the sim camera, render new training frames with it, retrain and score on the same frames as before. The noise then reaches the detector the way a real sensor's noise would. Gaussian noise pasted on afterward does not.

We don't have the real module yet, so `sensor_profile.py` stands in for it. It adds noise that grows with brightness, as a real sensor's does, and its spread is about 10 gray levels at mid-gray. The sim camera makes its grain a different way, in the renderer's post-process, so matching the two is a real test.

1. Build the stand-in's held-out copies:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/microduck/synthetic-data
   venv/bin/python scripts/sensor_profile.py apply --data datasets/held_out --profile real_like
   venv/bin/python scripts/sensor_profile.py apply --data datasets/held_out --profile real_like2
   ```

   This writes `datasets/held_out_real_like` and `held_out_real_like2`, with the labels copied unchanged. The first copy is the stand-in at its measured noise. The second is a worse module, with a spread of about 15 gray levels, and we use it to see what happens when we measured wrong.

2. Render a flat gray field with the sim camera at several grain amounts, then measure each frame's spread:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/isaacsim
   ./python.sh ~/microduck/synthetic-data/scripts/camera_card.py --grain 0.06 0.08 0.1 0.12 --light 200
   cd ~/microduck/synthetic-data
   venv/bin/python scripts/sensor_profile.py meter card/*.jpg
   ```

   Each line gives the gray level and the noise sigma. The grain amount is the renderer's film-grain setting, `/rtx/post/tvNoise/grainAmount`. At gray level 140, we read these sigmas:

   | Grain amount | Sigma at gray level 140 |
   | ---: | ---: |
   | 0.06 | 7.2 |
   | 0.08 | 9.4 |
   | 0.10 | 11.8 |
   | 0.12 | 14.2 |

   The stand-in's sigma at that level is 10.7, so we pick a grain of 0.09, which sits between the second and third rows at about 10.6. We matched at mid-gray because that is where most of the frame sits.

3. Render the training frames with that grain. We rendered ours with the duck's detector's recipe (random lighting, the training floors and toys) plus one flag. Our `generate.py` shows the flag:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/isaacsim
   ./python.sh ~/microduck/synthetic-data/scripts/generate.py --seed 1 --n 5000 --out train_matched --grain 0.09
   ```

   `--grain` sets the film grain on the sim camera before each frame is read. The layouts match the duck's detector's frame for frame, so the grain is the only difference between the two training sets.

4. Score the three detectors on the clean frames and both noisy copies:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/microduck/synthetic-data
   venv/bin/python scripts/evaluate.py --data datasets/held_out datasets/held_out_real_like datasets/held_out_real_like2 --model duck=models/duck_ball_person.onnx matched=models/duck_ball_person_matched_grain.onnx random=models/duck_ball_person_random_grain.onnx
   ```

   `matched` trained on grain 0.09. `random` trained on frames whose grain was drawn between 0.05 and 0.5 for every frame, with no measurement. The course files include both models, so you can score them without retraining.

![One held-out frame from the playroom in three versions: the clean sim camera, the stand-in module, and the sim camera with film grain at 0.30. The grain grows from left to right, and the sim's grain looks coarser than the stand-in's](images/O5-grain-strip.jpg)

![Bar chart of ball recall for four detectors on three test sets. On the clean set all four sit between 0.92 and 0.93. On the stand-in camera the duck's detector drops to 0.82, matched reaches 0.86, random 0.90 and the grain 0.30 detector 0.90. On the noisier stand-in the duck's detector drops to 0.78, matched reaches 0.82, random 0.88 and grain 0.30 reaches 0.90](images/O5-recall-by-camera.png)

**Check:** Ball recall on the two noisy sets should follow this pattern. The last row is a detector we trained at grain 0.30, which the course files don't include:

| Detector | Stand-in frames | Noisier stand-in frames |
| --- | ---: | ---: |
| `duck` | 0.82 | 0.78 |
| `matched` | 0.86 | 0.82 |
| `random` | 0.90 | 0.88 |
| Grain 0.30 | 0.90 | 0.90 |

On the clean frames all four stay between 0.92 and 0.93, and those differences are inside the noise. A paired bootstrap on the same 1,000 stand-in frames gives these gains in ball recall:

| Comparison | Gain | 95% interval |
| --- | ---: | ---: |
| `matched` over `duck` | 3 points | 1.6 to 4.7 |
| `random` over `matched` | 4 points | 2.9 to 5.6 |

We expected the matched camera to win, since it saw the exact noise level. It gained only 3 of the 10 points the stand-in costs `duck`. The detectors trained on stronger or mixed grain recovered 7 to 8. We think two things explain this, and we have not tested either. The sim's grain does not look like the stand-in's, as the strip above shows, and noise of one kind only partly carries over to another kind. A wide range of grain may also teach the detector to ignore pixel-scale texture whatever the grain looks like.

So the two levers work together here. Matching the camera is a measurement, and it moves recall by a few points. Randomizing the camera's grain moves it further, because we don't need the measurement to be right. We would still measure the real module, since the measurement tells us how wide a range to randomize.

:::{note}
The matched detector is cheap to make. The 5,000-frame render takes about 15 minutes, and the 30-epoch training run takes an hour or two on a modern GPU. The detector trained on random grain cost the same.
:::

## Troubleshooting

- The grain looks the same at every `--grain` value in the render. Open the frame, since the setting lives in the renderer's post-process, not the scene. Run the gray-field render at 0 and 0.3 to confirm the sigma changes.
- The measured sigma is far above 10 at a grain of 0.09. The grain strength depends on the gray level. We measured at level 140, so pass `--light 200` to `camera_card.py`. A dimmer field reads noisier, and a brighter one reads quieter.

## Practice

### Check Your Understanding

If you had a real module on your desk, which camera setting would you match first, and why?

:::{dropdown} Answer
We'd match the field of view first, through focal length and aperture. It sets how many pixels a ball at a given distance covers, and small balls are where the detector is weakest. Noise and exposure come next, measured the way this page does.
:::

## Key Takeaways

- Measure the sensing gap on your task before you model the sensor in detail.
- Noise in the sim camera is a second lever next to randomization. Matching a measured level helped a little, and randomizing the level helped more.
