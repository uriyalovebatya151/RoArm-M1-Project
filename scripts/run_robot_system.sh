#!/bin/bash

# Print startup banner
echo "[🚀 Starting Full RoArm Control Stack]"

# Set the path to the ROS 2 workspace (Project root)
WORKSPACE_PATH=$(realpath "$(dirname "$0")/..")

# Step 1: Source the ROS 2 environment
source /opt/ros/jazzy/setup.sh

# Check if the workspace has been built
if [ ! -f "$WORKSPACE_PATH/install/setup.bash" ]; then
    echo "[❗] ROS 2 workspace not built. Please run: colcon build"
    exit 1
fi

# Source the built workspace
source "$WORKSPACE_PATH/install/setup.bash"

# Step 2: Check if developer mode is enabled
USE_DEV_MODE=false
if [[ "$1" == "--dev" ]]; then
    USE_DEV_MODE=true
    echo "[🧪 Dev Mode Activated by User]"
fi

# Step 3: Detect and use the serial port only if not in dev mode
if [ "$USE_DEV_MODE" = false ]; then
    TTY_PORT=$(ls /dev/ttyUSB* 2>/dev/null | tail -n 1 | grep -o 'ttyUSB[0-9]*')
    DEVICE_PATH="/dev/$TTY_PORT"

    if [ -c "$DEVICE_PATH" ]; then
        echo "[🔌 Detected serial device: $DEVICE_PATH]"
        gnome-terminal -- bash -c "cd '$WORKSPACE_PATH' && ros2 run serial_ctrl serial_ctrl; exec bash"
    else
        echo "[❌ No serial device found. Skipping serial_ctrl node.]"
    fi
fi

# Step 4: Launch RViz with the appropriate setup
if [ "$USE_DEV_MODE" = true ]; then
    gnome-terminal -- bash -c "cd '$WORKSPACE_PATH' && source install/setup.bash && ros2 launch roarm no_serial_rviz_setup.launch.py; exec bash"
else
    gnome-terminal -- bash -c "cd '$WORKSPACE_PATH' && source install/setup.bash && ros2 launch roarm roarm.launch.py; exec bash"
fi

# Step 5: Open ESP32-CAM stream check
CAM_URL="http://10.126.93.138:81/stream"
if [ -f "$WORKSPACE_PATH/scripts/start_esp32_camera.py" ]; then
  gnome-terminal -- bash -c "echo '[📷 Checking ESP32-CAM Stream]'; cd '$WORKSPACE_PATH/scripts' && python3 start_esp32_camera.py --url '$CAM_URL'; exec bash"
else
  echo "[ℹ️] scripts/start_esp32_camera.py not found — skipping camera check."
fi

# Step 6: Start UDP listener in a new terminal (if not already running)
if pgrep -f discovery_responder.py > /dev/null; then
    echo "[⚠️ UDP listener already running. Skipping launch.]"
else
    if [ -f "$WORKSPACE_PATH/scripts/discovery_responder.py" ]; then
        gnome-terminal -- bash -c "echo '[📱 Starting UDP listener]'; cd '$WORKSPACE_PATH/scripts' && python3 discovery_responder.py; exec bash"
    else
        echo "[ℹ️] scripts/discovery_responder.py not found — skipping UDP listener."
    fi
fi

# Step 7: Run the main Python control script
MAIN_SCRIPT="$WORKSPACE_PATH/Project/src/main.py"
if [ -f "$MAIN_SCRIPT" ]; then
  gnome-terminal -- bash -c "echo '[🐍 Running Python Control Stack]'; cd '$WORKSPACE_PATH/Project/src' && source .venv/bin/activate 2>/dev/null || true; python3 main.py; exec bash"
else
  echo "[❗] main.py not found at $MAIN_SCRIPT"
fi

