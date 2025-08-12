"""
ROS 2 node to transform object position from camera frame to base_link frame.
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import PointStamped
from tf2_ros import Buffer, TransformListener
import tf2_geometry_msgs


class PointTransformer(Node):
    """
    Subscribes to /object_position_camera (PointStamped in camera frame),
    transforms it to 'base_link' frame using TF2, and republishes to /object_position_base.
    """

    def __init__(self):
        super().__init__("point_transformer")

        # TF2 setup
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

        # ROS 2 comms
        self.sub = self.create_subscription(
            PointStamped,
            "/object_position_camera",
            self.callback,
            10
        )
        self.pub = self.create_publisher(PointStamped, "/object_position_base", 10)

        self.get_logger().info("PointTransformer node started.")

    def callback(self, msg: PointStamped) -> None:
        """
        Transform incoming point to 'base_link' and publish.
        """
        try:
            transform = self.tf_buffer.lookup_transform(
                "base_link",                 # target frame
                msg.header.frame_id,         # source frame (e.g., 'camera_link')
                rclpy.time.Time(),           # latest available
                timeout=rclpy.duration.Duration(seconds=1.0)
            )

            transformed = tf2_geometry_msgs.do_transform_point(msg, transform)
            self.pub.publish(transformed)

            self.get_logger().info(
                f"Transformed point: x={transformed.point.x:.3f}, "
                f"y={transformed.point.y:.3f}, z={transformed.point.z:.3f}"
            )
        except Exception as e:
            self.get_logger().warning(f"TF transform failed: {e}")


def main(args=None):
    rclpy.init(args=args)
    node = PointTransformer()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()

