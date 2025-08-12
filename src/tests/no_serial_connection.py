import time
import rclpy
import cv2
import logging
import sys
import argparse
from enum import Enum, auto
from pathlib import Path
from no_serial_arm_controller import ArmController
# from perception.camera import Camera
# from perception.object_detector import ObjectDetector
from perception.depth_estimator import DepthEstimator
# from perception.distance_sensor_udp import DistanceSensorClient

#Logger
sys.stdout = open("roarm_log.txt", "a")
sys.stderr = open("roarm_log.txt", "a")

# Logging config: log to both console and file
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("roarm_log.txt"),
        logging.StreamHandler(sys.__stdout__)  # Stream to original terminal
    ]
)

logger = logging.getLogger(__name__)

# Constants
MODEL_PATH = Path(__file__).resolve().parent / "models" / "yolov8m.pt"
DEPTH_THRESHOLD = 0.45
ROTATION_DELAY = 2.0
APPROACH_DELAY = 0.3
CENTERING_THRESHOLD = 10  # pixels


class ArmState(Enum):
    MOVE_TO_START = auto()
    SCAN = auto()
    CENTER = auto()
    APPROACH = auto()
    GRIP = auto()
    RETURN_HOME = auto()
    DONE = auto()

def initialize_system(args):
    arm = ArmController()
    # camera = Camera(args.camera_url)
    # detector = ObjectDetector(MODEL_PATH)
    # depth = DepthEstimator()
    # sensor = DistanceSensorClient()
    return arm

def select_target_object(detector):
    labels = detector.list_labels()
    for idx, name in labels.items():
        print(f"{idx}: {name}")
    target_object = labels[int(input("Enter object index to detect:"))]
    logger.info(f"Target object: {target_object}")
    return target_object

def scan_for_object(arm, camera, detector, target_object):
    logger.info("🔄 State: SCAN")
    max_attempts = 5
    attempts = 0

    while True:
        frame, pil_img = camera.capture_image()
        if not frame:
            attempts += 1
            logger.warning(f"⚠️ Failed to capture image (attempt {attempts}/{max_attempts})")
            if attempts >= max_attempts:
                logger.error("❌ Max image capture attempts reached. Aborting scan.")
                return None
            time.sleep(1)
            continue

        attempts = 0  # reset counter on success

        result = detector.detect(frame, target_object)
        if result:
            label, bbox, conf = result
            logger.info(f"✅ Detected {label} ({conf:.2f}) at {bbox}")

            # Draw bounding box
            x1, y1, x2, y2 = bbox
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0,255,0), 2)
            cv2.putText(frame, f"{label} {conf:.2f}", (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,0), 2)
            cv2.imshow("Detection", frame)
            cv2.waitKey(1)

            return bbox  # only return when object is detected
        else:
            logger.info("🔍 No detection — rotating base...")
            if not arm.rotate_base():
                logger.warning("🛑 Finished scanning range — object not found.")
                return None
            time.sleep(ROTATION_DELAY)

def center_object(arm, camera, detector, target_object):
    logger.info("🔄 State: CENTER")
    centered = False
    while not centered:
        frame, pil_img = camera.capture_image()
        if not frame:
            continue

        result = detector.detect(frame, target_object)
        if not result:
            logger.warning("Lost object during centering.")
            return False

        label, bbox, conf = result
        x1, y1, x2, y2 = bbox
        obj_center_x = (x1 + x2) // 2
        frame_center_x = frame.shape[1] // 2
        offset_x = obj_center_x - frame_center_x

        logger.info(f"Object offset: {offset_x} pixels")

        if abs(offset_x) <= CENTERING_THRESHOLD:
            logger.info("🎯 Object centered.")
            centered = True
            return True
        else:
            if offset_x > 0:
                arm.adjust_l2_to_l3(direction="right")
            else:
                arm.adjust_l2_to_l3(direction="left")
            time.sleep(0.5)

def approach_object(arm, camera, detector, target_object):
    logger.info("🔄 State: APPROACH")
    while True:
        frame, pil_img = camera.capture_image()
        if not frame:
            continue

        result = detector.detect(frame, target_object)
        if not result:
            logger.warning("Lost object during approach.")
            return False

        label, bbox, conf = result
        x1, y1, x2, y2 = bbox
        obj_center_x = (x1 + x2) // 2
        frame_center_x = frame.shape[1] // 2
        offset_x = obj_center_x - frame_center_x

        logger.info(f"Object offset: {offset_x} pixels")

        if abs(offset_x) > CENTERING_THRESHOLD:
            if offset_x > 0:
                arm.adjust_l2_to_l3(direction="right")
            else:
                arm.adjust_l2_to_l3(direction="left")
            time.sleep(0.5)
            continue

        #d_sensor = 0.3  # TEMP: Replace with sensor.get_distance()
        #d_sensor = sensor.get_distance() or 999.0
        # logger.info(f"📏 Distance: {d_sensor:.2f} m")

        # if d_sensor < DEPTH_THRESHOLD:
        #     logger.info("🚦 Close enough. Ready to grip.")
        #     return True

        arm.move_forward()
        time.sleep(APPROACH_DELAY)

def grip_object(arm):
    logger.info("🔄 State: GRIP")
    arm.close_gripper()
    time.sleep(1.0)


def return_to_start(arm):
    logger.info("🔄 State: RETURN_HOME")
    arm.reset_arm()
    arm.open_gripper()
    time.sleep(1.0)

def check_sensor(sensor):
    d_sensor = sensor.get_distance() or 999.0
    logger.info(f"📏 Distance: {d_sensor:.2f} m")

def main():
    rclpy.init()
    parser = argparse.ArgumentParser()
    parser.add_argument('--camera_url', type=str, default="http://192.168.1.100/stream", help="ESP32-CAM stream URL")
    parser.add_argument('--sensor_port', type=int, default=12345, help="UDP port for distance sensor")
    args = parser.parse_args()

    arm =  initialize_system(args)

    while True:
        #arm.reset_arm()
        #time.sleep(1.0)
        # check_sensor(sensor)
        # target_object = select_target_object(detector)

        # bbox = scan_for_object(arm, camera, detector, target_object)
        # if bbox is None:
        #     rclpy.shutdown()
        #     return

        # if not center_object(arm, camera, detector, target_object):
        #     rclpy.shutdown()
        #     return

        # if not approach_object(arm, camera, detector, target_object):
        #     rclpy.shutdown()
        #     return

        # grip_object(arm)
        # return_to_start(arm)

        cont = input("Do you want to pick another object? (y/n): ")
        if cont.lower() != 'y':
            break

    logger.info("✅ DONE.")
    cv2.destroyAllWindows()
    rclpy.shutdown()

if __name__ == "__main__":
    main()


