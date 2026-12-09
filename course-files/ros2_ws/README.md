# ros2_ws: the course's ROS 2 packages

A colcon workspace with two `ament_python` packages:

| package | what it holds | used in |
|---|---|---|
| `duck_demo` | the ball game, the policy runner, ground-truth perception, the delivery check, the follow-a-person nodes, and `duck_demo.launch.py` | Software-in-the-Loop, Hardware-in-the-Loop |
| `duck_perception` | the detector node, the ground-plane ray cast, and the offline tools (`offline_check`, `frame_replay`, `person_clipped`) | Generating Synthetic Data, Swapping In Perception |

Build it inside the Isaac ROS container, in a virtual environment that has onnxruntime and OpenCV:

```bash
cd /workspaces/isaac_ros-dev/microduck/ros2_ws
python3 -m venv --system-site-packages venv
source venv/bin/activate
pip install onnxruntime opencv-python-headless "numpy<2"
colcon build --symlink-install
source install/setup.bash
ros2 pkg executables duck_demo
```

The lessons walk through this with the surrounding steps. `build/`, `install/`, `log/` and `venv/` are build output, so they stay out of git.
