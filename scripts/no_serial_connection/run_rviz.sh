#!/bin/bash

echo "[🧪 Setting up environment for RoArm (no serial connection)]"

# Workspace root
WORKSPACE_DIR=$(realpath "$(dirname "$0")/../..")  # Points to /home/csuser/RoArm-M1

# Source ROS 2 (Jazzy)
source /opt/ros/jazzy/setup.sh || {
    echo "[❌] Could not source ROS 2 Jazzy. Is it installed?";
    exit 1;
}

# Source workspace install
if [ ! -f "$WORKSPACE_DIR/install/setup.bash" ]; then
    echo "[❌] Workspace not built. Please run: colcon build"
    exit 1
fi

source "$WORKSPACE_DIR/install/setup.bash"

# Activate Python virtual environment
if [ -f "$WORKSPACE_DIR/.venv/bin/activate" ]; then
    source "$WORKSPACE_DIR/.venv/bin/activate"
    echo "[🐍] Python virtual environment activated."
else
    echo "[⚠️] No Python virtual environment found at $WORKSPACE_DIR/.venv"
fi

# Optional: Export dev mode flag
export ROARM_DEV_MODE=true

echo "[✅] Environment ready: workspace + ROS 2 + venv (no serial)"

