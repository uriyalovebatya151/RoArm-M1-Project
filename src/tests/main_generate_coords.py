import cv2
import torch
import numpy as np
import logging
import os
import urllib.request
from pathlib import Path
from datetime import datetime
from PIL import Image
import sys
from ultralytics import YOLO

# Add src/ to Python path so we can import from perception/
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from perception.depth_estimator import DepthEstimator

# Paths and setup
MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "yolov8m.pt"
OUTPUT_DIR = Path("coords_output")
OUTPUT_DIR.mkdir(exist_ok=True)

# Setup logging
logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(levelname)s - %(message)s')
logger = logging.getLogger("main_generate_coords")

def ensure_model_downloaded():
    if not MODEL_PATH.exists():
        logger.info("⬇️ YOLOv8m model not found. Downloading from GitHub...")
        url = "https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8m.pt"
        try:
            urllib.request.urlretrieve(url, str(MODEL_PATH))
            logger.info(f"✅ YOLOv8m model downloaded to {MODEL_PATH}")
        except Exception as e:
            logger.error(f"❌ Failed to download YOLOv8m model: {e}")
            raise

def capture_image(camera_url):
    logger.info("📸 Capturing image from camera...")
    cap = cv2.VideoCapture(camera_url)
    ret, frame = cap.read()
    cap.release()
    if not ret:
        logger.error("❌ Failed to capture image from ESP32 camera.")
        return None

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    img_path = OUTPUT_DIR / f"frame_{timestamp}.jpg"
    cv2.imwrite(str(img_path), frame)
    logger.info(f"✅ Image saved to {img_path}")
    return frame, img_path

def detect_and_estimate_depth_center(frame):
    logger.info("📦 Running YOLOv8m detection + MiDaS depth estimation...")

    yolo_model = YOLO(str(MODEL_PATH))
    results = yolo_model(frame)[0]

    if not results.boxes:
        logger.warning("⚠️ No objects detected.")
        return None

    box = results.boxes.xyxy[0].cpu().numpy().astype(int)
    x1, y1, x2, y2 = box
    cx, cy = (x1 + x2) // 2, (y1 + y2) // 2

    annotated = frame.copy()
    cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 255, 0), 2)
    cv2.circle(annotated, (cx, cy), 5, (0, 0, 255), -1)
    out_path = OUTPUT_DIR / "bounding_box.jpg"
    cv2.imwrite(str(out_path), annotated)
    logger.info(f"✅ Bounding box image saved to {out_path}")

    pil_image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    estimator = DepthEstimator()
    z = estimator.estimate(pil_image, (x1, y1, x2, y2))

    logger.info(f"📍 Center: ({cx}, {cy}), Estimated average depth in box: {z:.3f}")
    return cx, cy, z

def main():
    ensure_model_downloaded()

    camera_url = "http://192.168.72.138:81/stream"
    result = capture_image(camera_url)
    if result is None:
        logger.error("Camera capture failed. Exiting.")
        return

    frame, _ = result
    coords = detect_and_estimate_depth_center(frame)
    if coords is None:
        logger.error("No detection. Exiting.")
        return

    cx, cy, z = coords
    with open(OUTPUT_DIR / "xyz.txt", "w") as f:
        f.write(f"x={cx}, y={cy}, z={z:.4f}\n")

    logger.info("✅ Done.")

if __name__ == "__main__":
    main()

