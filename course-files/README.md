# Course Files

Everything you download or run in the Microduck learning path is in this folder. It's organized by module, and each module's folder mirrors the folder you use on your machine under `~/microduck/`.

## Get them

Clone the repository, then copy this folder to your home directory:

```bash
git clone https://github.com/isaac-sim/Getting-Started-With-Isaac-Sim.git
cp -rT Getting-Started-With-Isaac-Sim/course-files ~/microduck
```

Clone the repository rather than downloading a zip. Large files here (scenes, images and videos) are stored with [Git LFS](https://git-lfs.com/), and a zip contains only small pointer files in their place. Install Git LFS first (`sudo apt install git-lfs && git lfs install`) so the clone fetches the real files. If you only need the lessons, `GIT_LFS_SKIP_SMUDGE=1 git clone …` skips the large files.

## What's in it

| Folder | Module | Contents |
|---|---|---|
| `robot-import/` | Building and Importing Robots | `scripts/` for each lesson, `urdf/microduck.urdf` with its `urdf/meshes/` (Pollen Robotics geometry, Apache 2.0, with `LICENSE` and `NOTICE`), and the lesson milestones `building-04a2-start.usda`, `building-05-end.usda` and `building-06-end.usda` |
| `authoring/` | Authoring Simulation-Ready Assets | `milestones/` (the scene each lesson starts from), `reference/` (the finished assets to compare with, and `make_soda_can.py` from the Module Challenge), `check_playroom.py`, `check_asset.py` (the Module Challenge check), `measure_ball_width.py` and `scatter_toys.py` |
| `sil/` | Software-in-the-Loop Testing | `sil-02-start.usda` (the playroom to start from, layered over `authoring/milestones/authoring-04-end.usda`), `sim_demo.py` and `sim_walker.py` (the Isaac Sim side), `02_imu_graph.py`, `inspect_policy.py`, `sweep_table.py`, `trace_losses.py`, `follow_check.py`, `walk_results.py`. The pre-trained ONNX policies are omitted from this initial release and planned for a follow-up update |
| `synthetic-data/` | Generating Synthetic Data | `scripts/` for rendering, checking and scoring, `milestones/`, `training/`. The pre-trained detector models and pre-rendered evaluation datasets are omitted from this initial release and planned for a follow-up update |
| `ros2_ws/` | Software-in-the-Loop, Synthetic Data, Hardware-in-the-Loop | a colcon workspace with the `duck_demo` and `duck_perception` packages. See `ros2_ws/README.md` |

## What's not in it

We don't rehost files that other people publish, except the Microduck meshes, which Pollen Robotics shares under Apache 2.0 and which come with their license. The RT-DETR COCO detector (`rtdetr_v2_r18_coco.onnx`) is exported from the original model in the Synthetic Data module, and the NuRec sample scene comes from its own download page.
