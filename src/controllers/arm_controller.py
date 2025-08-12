"""
ROS 2 node for controlling a robotic arm via joint position commands.
"""

import time
import numpy as np
from sensor_msgs.msg import JointState
from rclpy.node import Node
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ArmController(Node):
    """
    ROS 2 node for controlling the robotic arm.
    Publishes to 'joint_states' and subscribes to '/joint_targets' from IK solver.
    """

    def __init__(self):
        super().__init__('arm_controller')

        # Publisher
        self.publisher_ = self.create_publisher(JointState, 'joint_states', 10)

        # Subscriber for IK commands
        self.create_subscription(JointState, '/joint_targets', self.joint_target_callback, 10)

        # Joint setup
        self.joint_names = ['base_to_L1', 'L1_to_L2', 'L2_to_L3', 'L3_to_L4', 'L4_to_L5_1_A']
        self.joint_state_msg = JointState()
        self.joint_state_msg.name = self.joint_names
        self.joint_state_msg.position = [0.0] * len(self.joint_names)

        # Safe default home position
        self.fixed_positions = [-1.884, 1.047, -1.182, -1.373, 0.0]

        # Motion parameters
        self.step_size = 0.05  # radians per step
        self.delay = 0.2       # seconds between steps

        # Scan state
        self.scan_offset = 0.2
        self.scan_steps = 4
        self.scan_counter = 0

        logger.info("✅ ArmController initialized.")

    # ========= Callbacks =========
    def joint_target_callback(self, msg: JointState):
        """
        Receives joint targets from IK solver and moves arm smoothly to them.
        """
        logger.info(f"📥 Received IK joint targets: {msg.position}")
        for name, target in zip(msg.name, msg.position):
            if name in self.joint_names:
                self.move_joint(name, target)
            else:
                logger.warning(f"Unknown joint: {name}")

    # ========= Movement =========
    def publish_joint_states(self):
        self.joint_state_msg.header.stamp = self.get_clock().now().to_msg()
        self.publisher_.publish(self.joint_state_msg)

    def move_joint_smoothly(self, joint_idx, target_angle, step_size=None, delay=None):
        if step_size is None:
            step_size = self.step_size
        if delay is None:
            delay = self.delay

        current_angle = self.joint_state_msg.position[joint_idx]
        while abs(current_angle - target_angle) > step_size:
            current_angle += step_size if target_angle > current_angle else -step_size
            self.joint_state_msg.position[joint_idx] = current_angle
            self.publish_joint_states()
            time.sleep(delay)

        self.joint_state_msg.position[joint_idx] = target_angle
        self.publish_joint_states()
        logger.info(f"Joint {self.joint_names[joint_idx]} reached {target_angle:.3f} rad.")

    def move_joint(self, joint_name, angle):
        if joint_name not in self.joint_names:
            logger.warning(f"Invalid joint name: {joint_name}")
            return False
        idx = self.joint_names.index(joint_name)
        self.move_joint_smoothly(idx, angle)
        return True

    def reset_arm(self):
        logger.info("🔄 Resetting arm to home position...")
        for idx, target in enumerate(self.fixed_positions):
            self.move_joint_smoothly(idx, target)
        self.scan_counter = 0

    # ========= Scanning =========
    def reset_scan(self):
        self.scan_counter = 0

    def scan_step(self):
        """
        Incrementally rotate base joint for scanning.
        Returns False when all steps are done.
        """
        if self.scan_counter >= self.scan_steps:
            logger.info("✅ Scan completed.")
            return False
        idx = self.joint_names.index('base_to_L1')
        target_angle = self.fixed_positions[0] + self.scan_offset * self.scan_counter
        self.move_joint_smoothly(idx, target_angle)
        self.scan_counter += 1
        return True

    # ========= Gripper =========
    def close_gripper(self):
        self.move_joint("L4_to_L5_1_A", -1.5)

    def open_gripper(self):
        self.move_joint("L4_to_L5_1_A", 0.0)

