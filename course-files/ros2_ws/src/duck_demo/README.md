# duck_demo: the ball game over ROS 2

This is the ROS 2 package the Software-in-the-Loop module runs. It lives in the `ros2_ws` colcon workspace, next to
`duck_perception`, which holds the detector. Build both with `colcon build --symlink-install` (lesson 00 has the steps).

| file | runs where | what it does |
|---|---|---|
| `../../../sil/sim_demo.py` | Isaac Sim (`./python.sh`) | the playroom scene and the duck, stepped in lockstep with the policy. Publishes `/clock /imu /joint_states /tf`, the head camera and `/sim/*` truth. `--friction F` sets the open plane's friction in `--walk-test` |
| `launch/duck_demo.launch.py` | ROS 2 Jazzy | starts the robot nodes and the test tools |
| `gt_perception` | ROS 2 | `perception:=gt`: `/ball_estimate`, `/person_estimate` from sim truth |
| `duck_perception/perception_node` | ROS 2 | `perception:=detector`: detector and ground-plane ray cast (from the `duck_perception` package) |
| `ball_game` | ROS 2 | the ball game → `/cmd_vel`, `/policy_select` |
| `microduck_runner` | ROS 2 | ONNX walk and kick policies at 50 Hz → `/joint_command` |
| `delivery_check`, `frame_done` | ROS 2 | test tools: scoring from truth; detector sync for lockstep |
| `../../../sil/sweep_table.py` | any Python 3 | one row per game from `delivery_check`'s `check_out` JSON files, plus delivered/falls/median |
| `config/fastdds_shm.xml` | both | FastDDS profile with a 16 MB shared-memory segment (camera images need it) |

The pre-trained ONNX policies and detectors are omitted from this initial release and planned for a follow-up update. The runner expects `duck_walk.onnx` (walking) and
`kick_right.onnx` (kicking; the runner mirrors it for the left foot). They are a matched pair, so keep them in one folder (the lessons copy both into `~/microduck/sil/`). The detector sits in
`~/microduck/sil/models/` or `~/microduck/synthetic-data/models/`. The launch file finds policies by name there, so
`policy:=duck_walk.onnx` works from any folder. With the same
`ROS_DOMAIN_ID` and `FASTRTPS_DEFAULT_PROFILES_FILE=<ros2_ws>/src/duck_demo/config/fastdds_shm.xml` in both terminals:

```
./python.sh ~/microduck/sil/sim_demo.py --scene ~/microduck/sil/sil-02-start.usda --seed 2 --out ~/demo_gt_2
ros2 launch duck_demo duck_demo.launch.py perception:=gt            # or perception:=detector
```

Launch arguments for HIL on a Jetson: `backend:=tensorrt` (detector), `lockstep:=false` (don't make the sim wait
for the detector; real time), `stats_file:=/path/stats.json` (runner timing, written at Ctrl+C), `check:=false`.

## Following a person (optional page)

`behavior:=follow` in `duck_demo.launch.py` starts `person_tracker` (a Kalman filter, `person_kf.py`) and `follow_person` (the
controller, `follow_ctrl.py`) instead of `ball_game`. `sim_demo.py --walker` spawns the walking person (`sim_walker.py`). The
`duck_perception` package adds `person_range.py` and the `person_clip` parameter. `sil/follow_check.py` scores a run folder.
Offline tests: `cd src/duck_demo && python3 -m pytest -q test` (numpy and pytest only).
