import time
import numpy as np
from sensor_msgs.msg import JointState
from rclpy.node import Node
import logging

# Logging setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ArmController(Node):
    """
    A ROS 2 node for controlling a robotic arm via joint position commands
    published to the 'joint_states' topic.
    """

    def __init__(self):
        super().__init__('arm_controller')

        # Publisher setup
        self.publisher_ = self.create_publisher(JointState, 'joint_states', 10)

        # Joint names and initial message
        self.joint_names = ['base_to_L1', 'L1_to_L2', 'L2_to_L3', 'L3_to_L4', 'L_4_to_L5_1_A']
        self.joint_state_msg = JointState()
        self.joint_state_msg.name = self.joint_names
        self.joint_state_msg.position = [0.0] * len(self.joint_names)

        # Default home/fixed positions (safe start pose)
        self.fixed_positions = [-3.140, 1.047, -1.124, -1.283, 0.0]

        # Motion parameters
        self.step_size = 0.05  # Radians per small step
        self.delay = 0.05      # Delay between steps (seconds)

        # Scanning parameters
        self.rotation_angles = np.linspace(-3.140, 3.140, 100)
        self.current_rotation_idx = 0

        logger.info("ArmController initialized.")

    def publish_joint_states(self):
        """Helper to publish the latest joint state with a proper timestamp."""
        self.joint_state_msg.header.stamp = self.get_clock().now().to_msg()
        self.publisher_.publish(self.joint_state_msg)

    def move_joint_smoothly(self, joint_idx, target_angle, step_size=None, delay=None):
        """
        Slowly moves a joint to the target angle in small increments.
        Args:
            joint_idx (int): Index of the joint in joint_names.
            target_angle (float): Target joint angle in radians.
            step_size (float): Amount to move each step (default self.step_size).
            delay (float): Delay between steps (default self.delay).
        """
        if step_size is None:
            step_size = self.step_size
        if delay is None:
            delay = self.delay

        current_angle = self.joint_state_msg.position[joint_idx]
        while abs(current_angle - target_angle) > step_size:
            if target_angle > current_angle:
                current_angle += step_size
            else:
                current_angle -= step_size

            self.joint_state_msg.position[joint_idx] = current_angle
            self.publish_joint_states()
            time.sleep(delay)

        # Final adjustment
        self.joint_state_msg.position[joint_idx] = target_angle
        self.publish_joint_states()
        logger.info(f"Joint {self.joint_names[joint_idx]} reached {target_angle:.3f} rad.")

    def rotate_base(self):
        """
        Rotates the base joint slowly across the predefined scanning range.
        Returns:
            bool: True if rotation succeeded, False if completed.
        """
        if self.current_rotation_idx >= len(self.rotation_angles):
            logger.info("Completed base scanning sequence.")
            return False

        base_angle = self.rotation_angles[self.current_rotation_idx]
        idx = self.joint_names.index('base_to_L1')
        self.move_joint_smoothly(idx, base_angle)
        logger.info(f"Scanning base to angle: {base_angle:.3f} rad")
        self.current_rotation_idx += 1
        return True

    def move_forward(self, step_size=None):
        """
        Moves the arm forward by increasing the 'L1_to_L2' joint slowly.
        """
        if step_size is None:
            step_size = 0.01  # small forward movement

        idx = self.joint_names.index('L1_to_L2')
        target = self.joint_state_msg.position[idx] + step_size
        self.move_joint_smoothly(idx, target)
        logger.info(f"Moved forward by {step_size:.3f} rad.")

    def adjust_l2_to_l3(self, direction):
        """
        Adjusts the 'L2_to_L3' joint slightly to help center the object.
        Args:
            direction (str): 'left' or 'right'
        """
        idx = self.joint_names.index('L2_to_L3')
        current_angle = self.joint_state_msg.position[idx]
        if direction == "left":
            target = current_angle - self.step_size
            logger.info(f"Adjusting {self.joint_names[idx]} LEFT.")
        elif direction == "right":
            target = current_angle + self.step_size
            logger.info(f"Adjusting {self.joint_names[idx]} RIGHT.")
        else:
            logger.warning(f"Unknown direction '{direction}' given to adjust_l2_to_l3.")
            return

        self.move_joint_smoothly(idx, target)

    def close_gripper(self):
        """
        Closes the gripper joint slowly.
        """
        idx = self.joint_names.index('L_4_to_L5_1_A')
        target = -1.5  # Closed position
        self.move_joint_smoothly(idx, target)
        logger.info("Gripper closed.")

    def open_gripper(self):
        """
        Opens the gripper joint slowly.
        """
        idx = self.joint_names.index('L_4_to_L5_1_A')
        target = 0.0  # Open position
        self.move_joint_smoothly(idx, target)
        logger.info("Gripper opened.")

    def reset_arm(self):
        """
        Resets all joints slowly to fixed safe start positions.
        """
        logger.info("Resetting arm to safe start position...")
        for idx, target in enumerate(self.fixed_positions):
            self.move_joint_smoothly(idx, target)
        self.current_rotation_idx = 0
        logger.info("Arm safely reset to default position.")

    def move_joint(self, joint_name, angle):
        """
        Moves a specific joint smoothly to the given angle.
        Args:
            joint_name (str): Joint name
            angle (float): Target angle in radians
        Returns:
            bool: True if successful, False if invalid joint name
        """
        if joint_name not in self.joint_names:
            logger.warning(f"Invalid joint name: {joint_name}")
            return False

        idx = self.joint_names.index(joint_name)
        self.move_joint_smoothly(idx, angle)
        return True
