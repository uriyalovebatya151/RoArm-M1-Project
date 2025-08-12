"""
ROS 2 node: listens for target points in /object_position_base and
publishes computed joint angles to /joint_targets using simple 3-DOF planar IK.
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import PointStamped
from sensor_msgs.msg import JointState
from math import atan2, sqrt, acos, sin, cos

class IKSolverNode(Node):
    """
    ROS 2 node to perform inverse kinematics for a 3-DOF planar arm
    given a 3D target point in the base frame.
    """

    def __init__(self):
        super().__init__('ik_solver_node')

        # Subscribes to object position in base frame
        self.sub = self.create_subscription(
            PointStamped,
            '/object_position_base',
            self.callback,
            10
        )

        # Publishes joint targets
        self.pub = self.create_publisher(JointState, '/joint_targets', 10)

        # Arm segment lengths (meters)
        self.declare_parameters(
            namespace='',
            parameters=[
                ('L1', 0.062),  # Base to shoulder height
                ('L2', 0.17),   # Shoulder to elbow
                ('L3', 0.12)    # Elbow to wrist
            ]
        )

    def callback(self, msg: PointStamped):
        """Receives target point in base frame and solves IK."""
        x, y, z = msg.point.x, msg.point.y, msg.point.z
        L1 = self.get_parameter('L1').value
        L2 = self.get_parameter('L2').value
        L3 = self.get_parameter('L3').value

        self.get_logger().info(
            f"🎯 IK target in base frame: x={x:.3f}, y={y:.3f}, z={z:.3f}"
        )

        # Base rotation
        theta1 = atan2(y, x)

        # Planar distance from shoulder joint
        r = sqrt(x**2 + y**2)
        s = z - L1

        # Law of cosines for elbow angle
        D = (r**2 + s**2 - L2**2 - L3**2) / (2 * L2 * L3)

        if abs(D) > 1.0:
            self.get_logger().warn("⚠️ Target out of reach — ignoring.")
            return

        # Elbow angle
        theta3 = atan2(sqrt(1 - D**2), D)

        # Shoulder angle
        theta2 = atan2(s, r) - atan2(L3 * sin(theta3), L2 + L3 * cos(theta3))

        # Package joint states
        js = JointState()
        js.header.stamp = self.get_clock().now().to_msg()
        js.name = ['base_to_L1', 'L1_to_L2', 'L2_to_L3']
        js.position = [theta1, theta2, theta3]

        self.pub.publish(js)
        self.get_logger().info(f"✅ Published IK joint targets: {js.position}")


def main(args=None):
    rclpy.init(args=args)
    node = IKSolverNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()

