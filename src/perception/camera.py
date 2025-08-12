"""
camera.py
Minimal HTTP-snapshot camera (ESP32‑CAM) with optional undistortion using CameraCalibrator.
One public method: capture() -> (frame_bgr, frame_pil) or (None, None)
"""

from __future__ import annotations
from io import BytesIO
from pathlib import Path
from typing import Optional, Tuple
import logging

import cv2
import numpy as np
import requests
from PIL import Image

from .camera_calibrator import CameraCalibrator  # adjust import if paths differ

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Camera:
    """
    Example:
        cam = Camera("http://<esp32-ip>/capture", calib_path="config/camera_calib.npz")
        frame_bgr, frame_pil = cam.capture()
    """

    def __init__(self, snapshot_url: str, calib_path: Optional[str] = None, timeout_s: float = 5.0):
        """
        Args:
            snapshot_url: HTTP endpoint returning a JPEG snapshot (e.g., ESP32‑CAM /capture).
            calib_path: Optional path to .npz with 'camera_matrix' + 'dist_coeffs'.
            timeout_s: HTTP request timeout.
        """
        self.url = snapshot_url
        self.timeout_s = timeout_s
        self.K: Optional[np.ndarray] = None
        self.D: Optional[np.ndarray] = None

        if calib_path and Path(calib_path).exists():
            K, D = CameraCalibrator().load_calibration(calib_path)
            if K is not None and D is not None:
                self.K, self.D = K, D
                logger.info(f"Loaded calibration from {calib_path}")
            else:
                logger.warning(f"Calibration file missing keys at {calib_path}")

    def capture(self) -> Tuple[Optional[np.ndarray], Optional[Image.Image]]:
        """
        Capture one frame. If calibration is loaded, returns undistorted frame.

        Returns:
            (frame_bgr, frame_pil) or (None, None) on failure.
        """
        try:
            r = requests.get(self.url, timeout=self.timeout_s)
            r.raise_for_status()
            pil = Image.open(BytesIO(r.content)).convert("RGB")
            frame_bgr = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)

            if self.K is not None and self.D is not None:
                frame_bgr = CameraCalibrator.undistort(frame_bgr, self.K, self.D)
                pil = Image.fromarray(cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB))

            return frame_bgr, pil
        except Exception as e:
            logger.error(f"Capture failed: {e}")
            return None, None

