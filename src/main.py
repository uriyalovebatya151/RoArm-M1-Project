"""
Full RoArm-M1 control pipeline: detection → depth → TF transform → IK → Arm movement

Pipeline Flow:
1. User selects object from YOLOv8’s detectable household items.
2. Arm resets to safe start.
3. Scan loop:
    Rotate base in steps
    Capture image
    Detect object with YOLOv8
    Estimate depth with DepthEstimator
    Publish PointStamped in camera frame (/object_position_camera)
4. PointTransformer converts to base frame.
5. IKSolverNode computes joint angles → publishes /joint_targets.
6. ArmController (manual approach here; can be sub to /joint_targets later).
7. DistanceSensorClient checks for obstacles.
8. Gripper closes.
9. Arm returns home.
10. Ask if user wants another pick.
"""

import time
import cv2
import rclpy
import logging
import threading
from pathlib import Path
from enum import Enum, auto
from geometry_msgs.msg import PointStamped
from rclpy.executors import MultiThreadedExecutor

# ===== Project Modules =====
from controllers.arm_controller import ArmController
from controllers.point_transformer import PointTransformer
from controllers.ik_solver_node import IKSolverNode
from perception.camera import Camera
from perception.object_detector import ObjectDetector
from perception.depth_estimator import DepthEstimator
from perception.distance_sensor_udp import DistanceSensorClient

# ===== Config =====
MODEL_PATH = Path(__file__).resolve().parent / "models" / "yolov8m.pt"
CAMERA_URL = "http://10.126.93.138:81/capture"  # snapshot endpoint matches Camera.capture()
CALIB_PATH = "config/camera_calib.npz"          # optional calibration file
DIST_SENSOR_PORT = 12345
CENTERING_THRESHOLD_PX = 30
DEPTH_APPROACH_THRESHOLD = 0.45  # relative (tune to your scene)
SAFE_DISTANCE_M = 0.02           # 2 cm stop

logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Menu list (filtered against YOLO names at runtime)
HOUSEHOLD_OBJECTS = ["cup", "bottle", "book", "cell phone", "remote", "scissors", "fork", "knife", "spoon", "chair"]


class ArmState(Enum):
    MOVE_TO_START = auto()
    SCAN = auto()
    APPROACH = auto()
    GRIP = auto()
    RETURN_HOME = auto()
    DONE = auto()


def choose_target(detector: ObjectDetector) -> str:
    labels = detector.list_labels()
    valid = [o for o in HOUSEHOLD_OBJECTS if o in labels.values()]
    if not valid:
        raise RuntimeError("No overlapping labels between household list and YOLO model.")
    print("\nSelect an object to pick up:")
    for i, obj in enumerate(valid):
        print(f"{i}: {obj}")
    while True:
        try:
            idx = int(input("Enter number: ").strip())
            if 0 <= idx < len(valid):
                logger.info(f"🎯 Target object: {valid[idx]}")
                return valid[idx]
        except Exception:
            pass
        logger.warning("Invalid choice, try again.")


def main():
    rclpy.init()

    # === ROS 2 nodes ===
    arm = ArmController()
    point_tf = PointTransformer()
    ik_solver = IKSolverNode()

    executor = MultiThreadedExecutor()
    for n in (arm, point_tf, ik_solver):
        executor.add_node(n)

    # spin background
    spin_thread = threading.Thread(target=executor.spin, daemon=True)
    spin_thread.start()

    # Create a publisher for /object_position_camera (input to PointTransformer)
    cam_point_pub = arm.create_publisher(PointStamped, "/object_position_camera", 10)

    # === Perception & safety ===
    camera = Camera(CAMERA_URL, calib_path=CALIB_PATH)
    detector = ObjectDetector(str(MODEL_PATH))
    depth_estimator = DepthEstimator()
    distance_sensor = DistanceSensorClient(udp_port=DIST_SENSOR_PORT, min_valid_m=0.01, max_valid_m=0.15)

    try:
        while True:
            target_label = choose_target(detector)
            state = ArmState.MOVE_TO_START
            found_bbox = None

            while state != ArmState.DONE:
                if state == ArmState.MOVE_TO_START:
                    arm.reset_arm()
                    state = ArmState.SCAN

                elif state == ArmState.SCAN:
                    logger.info("Scanning for target...")
                    found_bbox = None
                    arm.reset_scan()
                    while arm.scan_step():
                        frame_bgr, frame_pil = camera.capture()
                        if frame_bgr is None:
                            continue
                        det = detector.detect(frame_bgr, target_label, draw=True, save=False)
                        if det:
                            found_bbox = det.bbox
                            cv2.imshow("Detection", frame_bgr)
                            cv2.waitKey(1)

                            # Estimate relative depth for Z
                            avg_depth = depth_estimator.estimate(frame_pil, found_bbox, return_full_map=False)
                            if avg_depth is None:
                                logger.warning("Depth estimation failed; continuing scan.")
                                continue

                            # Publish bbox center as PointStamped (camera frame)
                            x1, y1, x2, y2 = found_bbox
                            cx = (x1 + x2) / 2.0
                            cy = (y1 + y2) / 2.0
                            msg = PointStamped()
                            msg.header.frame_id = "camera_link"
                            msg.header.stamp = arm.get_clock().now().to_msg()
                            msg.point.x = float(cx)
                            msg.point.y = float(cy)
                            msg.point.z = float(avg_depth)  # relative depth for now
                            cam_point_pub.publish(msg)
                            break
                    state = ArmState.APPROACH if found_bbox else ArmState.DONE

                elif state == ArmState.APPROACH:
                    logger.info("Approaching (manual control; safety-checked)...")
                    if not found_bbox:
                        state = ArmState.DONE
                        continue

                    while True:
                        # Safety first: distance sensor
                        d = distance_sensor.get_distance()
                        if d is not None and d < SAFE_DISTANCE_M:
                            logger.warning(f"⛔ Too close ({d:.3f} m). Stopping approach.")
                            break

                        frame_bgr, frame_pil = camera.capture()
                        if frame_bgr is None:
                            logger.warning("Camera capture failed during approach.")
                            break

                        # Re-detect to refresh bbox
                        det = detector.detect(frame_bgr, target_label, draw=True, save=False)
                        if not det:
                            logger.info("Target lost; stopping approach.")
                            break

                        found_bbox = det.bbox
                        cv2.imshow("Detection", frame_bgr)
                        cv2.waitKey(1)

                        # Depth progress
                        avg_depth = depth_estimator.estimate(frame_pil, found_bbox, return_full_map=False)
                        if avg_depth is not None and avg_depth < DEPTH_APPROACH_THRESHOLD:
                            logger.info("Depth threshold reached — close enough to grip.")
                            break

                        # Minimal centering + forward micro-step
                        H, W = frame_bgr.shape[:2]
                        cx_frame = W // 2
                        x1, y1, x2, y2 = found_bbox
                        cx_bbox = (x1 + x2) // 2
                        offset = cx_bbox - cx_frame
                        if abs(offset) > CENTERING_THRESHOLD_PX:
                            arm.adjust_l2_to_l3("right" if offset > 0 else "left")
                        else:
                            arm.move_forward(step_size=0.01)

                        # Keep feeding TF/IK with the updated point (future-proof)
                        msg = PointStamped()
                        msg.header.frame_id = "camera_link"
                        msg.header.stamp = arm.get_clock().now().to_msg()
                        msg.point.x = float((x1 + x2) / 2.0)
                        msg.point.y = float((y1 + y2) / 2.0)
                        msg.point.z = float(avg_depth if avg_depth is not None else 0.0)
                        cam_point_pub.publish(msg)

                    state = ArmState.GRIP

                elif state == ArmState.GRIP:
                    arm.close_gripper()
                    time.sleep(0.5)
                    state = ArmState.RETURN_HOME

                elif state == ArmState.RETURN_HOME:
                    arm.reset_arm()
                    state = ArmState.DONE

            # Ask user to continue
            cont = input("\nPick another object? (y/n): ").strip().lower()
            if cont != 'y':
                break

        logger.info("Pipeline complete.")

    except KeyboardInterrupt:
        logger.info("🛑 Interrupted by user.")

    finally:
        try:
            distance_sensor.shutdown()
        except Exception:
            pass
        cv2.destroyAllWindows()
        for n in (arm, point_tf, ik_solver):
            try:
                executor.remove_node(n)
                n.destroy_node()
            except Exception:
                pass
        rclpy.shutdown()


if __name__ == "__main__":
    main()

