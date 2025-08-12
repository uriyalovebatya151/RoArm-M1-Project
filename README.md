# RoArm-M1 – Low-Cost Modular Robotic Arm for Wheelchairs

**Final Project – Electrical Engineering & Computer Science**  
**Hebrew University of Jerusalem**  
**Authors:** Yifa Admoni & Batya Mayer

---

## 📖 Overview
RoArm-M1 is a **low-cost, modular robotic arm system** designed to assist wheelchair users in performing essential object manipulation tasks in real-world environments.

The system integrates:
- **ESP32-CAM** for live video streaming
- **YOLOv8** for real-time object detection
- **MiDaS** for monocular depth estimation
- **ROS 2** (Jazzy) for robot control and coordinate transformations
- **Inverse Kinematics Solver** for motion planning
- **Distance Sensor** for obstacle detection
- **Custom Arm Controller** for safe, step-by-step motion execution

---

## 🏆 Features
- **Household Object Detection** – supports common YOLOv8 objects (e.g., cup, bottle, book, remote, scissors)
- **Automatic Depth Estimation** – estimates distance from monocular video
- **Coordinate Transformation** – converts camera frame detections to the robot's base frame
- **Real-Time Inverse Kinematics** – calculates joint angles for target positions
- **Safety Checks** – ensures no obstacles before movement
- **Modular & Expandable** – easy to integrate new sensors or algorithms

---

## 🚀 Quick Start

### 1. Install ROS 2 Jazzy
Follow the [ROS 2 Jazzy Installation Guide](https://docs.ros.org/en/jazzy/Installation.html).

### 2. Clone the Repository
```bash
git clone https://github.com/yourusername/RoArm-M1.git
cd RoArm-M1
```

### 3. Build the Workspace

```bash
colcon build
source install/setup.bash
```

### 4. Install Python Dependencies

```bash
cd Project/src
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 5. Run the Full System

```bash
chmod +x scripts/run_robot_system.sh
./scripts/run_robot_system.sh
```

For **developer mode** (no serial hardware):

```bash
./scripts/run_robot_system.sh --dev
```

---

## 📂 Project Structure

```
Project/
├── launch/               # ROS 2 launch files
├── scripts/              # Utility scripts (startup, camera, UDP listener)
├── src/                  # Main Python source code
├── Arduino/              # ESP32 & microcontroller code
├── log/                  # System logs
├── README.md             # This file
└── package.xml / setup.py
```

---

## 🛠 Hardware

* RoArm-M1 robotic arm (Waveshare)
* ESP32-CAM module
* Arduino Nano (distance sensor control)
* HC-SR04 or similar distance sensor

---

## 📜 License

MIT License – see [LICENSE](LICENSE) for details.

---

## 👥 Acknowledgments

Developed in collaboration with **Yad Sarah**
YOLOv8 by [Ultralytics](https://github.com/ultralytics/ultralytics)
MiDaS by [Intel ISL](https://github.com/isl-org/MiDaS)
ROS 2 by [Open Robotics](https://www.ros.org/)

````

---


