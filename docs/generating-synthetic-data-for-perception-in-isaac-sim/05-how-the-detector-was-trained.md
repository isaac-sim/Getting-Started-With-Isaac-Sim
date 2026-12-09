---
pager-prev: 04-inspecting-coverage-and-splitting
pager-next: 06-testing-the-detector-and-tracing-its-mistakes
---

# How the Detector Was Trained

```{raw} html
:file: ../_includes/module-types/hands-on.html
```

We trained two detectors on the same 5,000 scene layouts. Both achieved a ball recall of 0.92 on the held-out test set. But there's one important difference in how they were trained.

**Predict:** What did we change between the two detectors?

:::{dropdown} Answer

Lighting. The random-light detector (A) trained on images with randomized dome, sun, and lamp lighting. The fixed-light detector (B) trained with a single fixed white light. Everything else stayed the same: the scene layouts, random seed, model, and training settings.

:::

We won't train a detector in this lesson. Instead, we'll look at the training settings and logs that come with the course.

We want to know what stayed the same between the two detectors. Then any difference between them comes from lighting alone.

## Fine-Tuning a Pretrained Detector

Training an object detector from scratch takes a lot of data and computing power. We can save both by starting with a model that already knows how to recognize common objects.

Our starting point is **RT-DETRv2-R18**, the smallest RT-DETRv2 model, pretrained on the COCO dataset. We then **fine-tune** it using images rendered in Isaac Sim. Fine-tuning simply means continuing to train an existing model on a new dataset.

````{only} html

```{raw} html
<figure>
  <iframe class="interactive-learning-diagram" src="../_static/interactive/finetune-pipeline.html" title="From a pretrained detector to the duck: RT-DETRv2-R18 pretrained on COCO, fine-tuned on Isaac Sim frames, best-epoch weights, export to ONNX, and the duck's perception node. Select a stage for its details." loading="lazy" style="display:block; width:100%; height:200px; border:0;"></iframe>
</figure>
```

````

````{only} not html

```{figure} images/05-finetune-pipeline.svg
:alt: Five stages in order. 1 RT-DETRv2-R18, pretrained on COCO. 2 Fine-tune on Isaac Sim frames. 3 Best epoch, the weights with the lowest validation loss. 4 Export to ONNX. 5 The duck's perception node.
:width: 100%
```

````

We use the Hugging Face `transformers` library for training. RT-DETR is also supported by Isaac ROS, so we can deploy this type of detector in the duck's software stack. NVIDIA TAO provides another way to fine-tune models from the same family. See the [RT-DETR documentation in the TAO Toolkit](https://docs.nvidia.com/tao/tao-toolkit/latest/text/cv_finetuning/pytorch/object_detection/rt_detr.html).

:::{admonition} Editor's note
:class: note
We chose RT-DETR over alternatives like YOLO mainly because it works with Isaac ROS. That makes it easier to deploy a fine-tuned model on the duck without building a separate conversion pipeline. NVIDIA also publishes RT-DETR performance benchmarks for Jetson modules, giving us a starting point for choosing hardware. Another advantage is that RT-DETR doesn't require non-maximum suppression, a post-processing step used to remove overlapping detections. That's one less step to handle when exporting the model and building the perception node.
:::

Both detectors use the same training setup:

- **Dataset:** 5,000 rendered scene layouts at 640×360 resolution, generated with seed 1.
- **Training:** 30 epochs with identical settings. An **epoch** is one pass over all the training frames. That is long enough for the validation curves to level off, as we'll see below. The configuration files contain the full settings.
- **Augmentation:** Horizontal flipping only. We leave color jitter off so any lighting variation comes from the renderer.
- **Validation:** We hold out 5% of the frames and never train on them, so they show how well each model handles frames it hasn't seen. The **validation loss** is the loss measured on those held-out frames. For each detector, we keep the weights from the epoch with the lowest validation loss. After that point the model tends to overfit: it starts memorizing the training frames instead of learning what carries over to new ones.

The only difference is the lighting used to generate the images. The random-light detector sees randomized lighting, while the fixed-light detector always sees the same white light.

Even with randomized lighting, the scene layouts remain identical. That's because lighting uses a separate random stream.

![One playroom layout rendered five times from the duck's head camera: a pink ball and a gray golf ball on a blue rug in front of a wooden floor, with a toy bottle and a dark cube behind them. The top row has the fixed white light on the left and the random light on the right. The bottom row has three more random-light renders. Every picture has the same objects in the same places. Only the brightness, color, and shadows change.](images/05-same-layout-two-lightings.png)

Why go to the trouble of changing just one setting?

Because we want a fair comparison. If we changed the lighting and the scene layouts at the same time, we wouldn't know which change was responsible for any difference in performance.

:::{note}
The detector the duck actually runs is `duck_ball_person.onnx`. It follows the random-light detector's training approach but also includes the playroom's wooden ball and rings as unlabeled look-alikes. These help the detector learn not to mistake those objects for the ball we're trying to find. We include the random-light and fixed-light detectors in the course specifically to explore the effect of lighting.
:::

## Read the Training Setup

Let's check the training files to see how closely the two runs match.

You'll find the configuration files and training logs in `~/microduck/synthetic-data/training/`. Each configuration records the dataset and settings used to train its detector.

1. **Compare the configuration files.**

   Run:

   ```{code-block} bash
   :class: copy-code run-code

   diff ~/microduck/synthetic-data/training/train_config_randomized_lighting.json ~/microduck/synthetic-data/training/train_config_fixed_lighting.json
   ```

2. **Look for the differences.**

   Apart from the detector names, which setting changed?

3. **Compare the training curves.**

   You can use the curves shown below or generate them yourself:

   ```{code-block} bash
   :class: copy-code run-code

   cd ~/microduck/synthetic-data
   venv/bin/python scripts/plot_training.py --run randomized=training/train_log_randomized_lighting.jsonl fixed=training/train_log_fixed_lighting.jsonl --out training/curves.png
   ```

   ![Two line charts of training progress over 30 epochs for the random-light detector (blue) and the fixed-light detector (red). Left, training loss on a log scale: both runs start near 47 and fall steeply to about 4 by epoch 2, then ease down to roughly 1.7 by epoch 30, with the two lines almost on top of each other. Right, validation loss: both drop quickly over the first five epochs, then level off around epoch 10 with small fluctuations. Both settle between 1.8 and 1.9 and the two lines overlap. Dots mark the best epochs: random-light at epoch 17 with 1.79 and fixed-light at epoch 20 with 1.78.](images/05-training-curves-randomized-vs-fixed.png)

Look at the validation loss for each detector. When does it stop improving noticeably? Which epoch produced the best result?


**Check your results:**

:::{dropdown} Answer

The `diff` command shows just two differences: the detector name and the lighting setting.

- Random-light detector (A): `"lighting": "random"`
- Fixed-light detector (B): `"lighting": "fixed"`

The output is shown below.

![A terminal window showing the diff command and its output. Line 2 differs in the detector name, from duck_ball_person_randomized_lighting to duck_ball_person_fixed_lighting. Line 7 differs in the lighting setting, from "random" to "fixed", and both lines are boxed in green.](images/05-config-diff.png)

The validation loss drops quickly during the first five epochs. By around epoch 10, both curves have mostly leveled off, although they continue to fluctuate.

Both validation losses level off between about 1.8 and 1.9, and the two curves overlap, with the fixed-light detector's slightly lower.

The plotting script reports the best epochs:

| Detector | Best epoch (plotting script) | Validation loss | Log entry (`"epoch"` field) |
|---|---|---|---|
| Random-light | 17 | 1.790 | 16 |
| Fixed-light | 20 | 1.780 | 19 |

The script numbers epochs starting at 1, but the `"epoch"` field in the logs starts at 0, so the log entries in the last column are one lower.

The two detectors validate on different frames, each from its own training set, so we can't rank their losses against each other. The fixed-light detector's validation images use the same fixed lighting as its training images, so its loss only tells us how it does in that lighting.

A low validation loss doesn't tell us how a detector will perform under different lighting conditions.

:::

## Practice

### Check Your Understanding

**1. Why did we turn off color jitter for this comparison?**

:::{dropdown} Answer

Color jitter changes an image's brightness and color during training. That introduces another source of lighting variation.

If we enabled it, the fixed-light detector would see changes in brightness and color even though its rendered scenes use fixed lighting.

By turning it off, we can isolate the effect of lighting randomization in the renderer.

:::

**2. The fixed-light detector has a low validation loss. Does that mean it will work just as well in a dimly lit room? Why or why not?**

:::{dropdown} Answer

Not necessarily.

The fixed-light detector's validation images use the same fixed white lighting as its training images. A low validation loss tells us it performs well under those familiar conditions, but it doesn't tell us how it will handle dim or warm lighting.

To find out, we need to test both detectors on images with different lighting conditions.

:::

## Key Takeaways

- **Change one variable at a time.** When comparing models, keeping everything else the same makes it easier to understand what caused a difference in performance.
- **Validation results depend on the test conditions.** A low validation loss is encouraging, but it doesn't guarantee that a detector will work equally well in conditions it hasn't seen.

## Go Further

Want to explore the training process yourself?

- **Fine-tune RT-DETR with NVIDIA TAO:** Follow the [RT-DETR documentation in the TAO Toolkit](https://docs.nvidia.com/tao/tao-toolkit/latest/text/cv_finetuning/pytorch/object_detection/rt_detr.html).
- **Explore the pretrained model:** Our training script uses Hugging Face `transformers` to fine-tune [`PekingU/rtdetr_v2_r18vd`](https://huggingface.co/PekingU/rtdetr_v2_r18vd).