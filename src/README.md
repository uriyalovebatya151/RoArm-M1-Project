# 📂 RoArm-M1 Source Code

**Final Project – Electrical Engineering & Computer Science**  
**Hebrew University of Jerusalem**  
**Authors:** Yifa Admoni & Batya Mayer

---

## 📁 Directory Structure
```

src/
├── config/                 # Camera & TF configuration files
├── controllers/            # Robot control & motion planning
│   ├── arm\_controller.py   # Executes safe, step-by-step arm movement
│   ├── ik\_solver\_node.py   # ROS 2 node for inverse kinematics
│   └── point\_transformer.py# ROS 2 node for coordinate transformation
├── perception/             # Vision & sensing
│   ├── camera.py           # ESP32-CAM interface
│   ├── object\_detector.py  # YOLOv8 object detection
│   ├── depth\_estimator.py  # MiDaS depth estimation
│   └── distance\_sensor\_udp.py # UDP client for distance sensor
├── models/                 # YOLOv8 weights
├── main.py                 # Full control pipeline (detection → IK → motion)
├── requirements.txt        # Python dependencies
└── roarm\_log.txt           # Runtime logs

```

---

## 🔄 Main Pipeline Flow
1. **User selects** an object from a predefined household items list.
2. **Arm resets** to a safe start position.
3. **Scan loop**: rotate base, capture frame, run YOLOv8 detection.
4. **Depth estimation** using MiDaS.
5. **PointTransformer** converts detection coordinates to base frame.
6. **IKSolverNode** computes joint targets and publishes `/joint_targets`.
7. **ArmController** moves the arm step-by-step.
8. **DistanceSensorClient** verifies no obstacles before approach.
9. **Gripper closes** to pick object.
10. **Return home** and prompt for another object.

---

## 🧑‍💻 Developer Notes
- All ROS 2 nodes (`PointTransformer`, `IKSolverNode`, `ArmController`) are run in a **MultiThreadedExecutor** from `main.py`.
- `main.py` is interactive – it will prompt for an object and allow multiple picks.
- The **YOLOv8 model** must be placed in `src/models/` (default: `yolov8m.pt`).
- Depth estimation defaults to **MiDaS small** for CPU performance.
- UDP listener for the distance sensor runs via `scripts/discovery_responder.py`.

---

## 🧪 Running Locally
From the `Project/` root:
```bash
source install/setup.bash
cd src
source .venv/bin/activate
python3 main.py
````

Or use the startup script:

```bash
../scripts/run_robot_system.sh
```

```
