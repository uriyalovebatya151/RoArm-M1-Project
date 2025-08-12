from pathlib import Path
import time
import rclpy
import logging

from perception.object_detector import ObjectDetector


SNAPSHOT_URL = "http://192.168.104.138:81/capture"
#SENSOR_URL = "http://192.168.20.6/distance"
MODELS_DIR = Path(__file__).resolve().parent
SUB_DIR = MODELS_DIR/"models"
MODEL_PATH = SUB_DIR/"yolov8m.pt"
DEPTH_THRESHOLD = 0.45
ROTATION_DELAY = 2.0
APPROACH_DELAY = 0.3

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)



def main():
    """
    Main control loop:
    - Initializes all subsystems
    - Moves the base and scans for the target object
    - Approaches the detected object based on depth
    - Closes the gripper when close enough
    """
    rclpy.init()

    logger.info("Initializing subsystems...")
    
    detector = ObjectDetector(MODEL_PATH)
    #depth = DepthEstimator()
    #sensor = DistanceSensorClient(sensor_url=SENSOR_URL)

    # Start position
    

    # Let user pick object
    labels = detector.list_labels()
    for idx, name in labels.items():
        print(f"{idx}: {name}")
    target_object = labels[int(input("Enter object index to detect: "))]
    logger.info(f"Looking for target object: {target_object}")

    # Phase 1: Rotate base and scan environment
    logger.info("Scanning environment by rotating base...")
    detected = False
    


    logger.info("Task complete. Shutting down.")
    rclpy.shutdown()

if __name__ == "__main__":
    main()
