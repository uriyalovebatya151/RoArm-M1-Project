"""
Lightweight chessboard-based camera calibrator for intrinsics + distortion.
"""

from __future__ import annotations
from pathlib import Path
from typing import Optional, Tuple, Dict, List
import logging
import os

import cv2
import numpy as np

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class CameraCalibrator:
    """
    Handles camera calibration using chessboard pattern images.
    Stores intrinsic parameters (K) and distortion coefficients (D).
    """

    def __init__(self, checkerboard_dims: Tuple[int, int] = (9, 6), square_size: float = 0.024):
        """
        Args:
            checkerboard_dims: (cols, rows) inner corners of the chessboard (NOT squares).
            square_size: physical size of one square (meters by default).
        """
        self.checkerboard_dims = checkerboard_dims
        self.square_size = square_size

        cols, rows = checkerboard_dims
        objp = np.zeros((rows * cols, 3), np.float32)
        objp[:, :2] = np.mgrid[0:cols, 0:rows].T.reshape(-1, 2)
        objp *= square_size

        self._objp_template = objp
        self.objpoints: List[np.ndarray] = []  # 3D points
        self.imgpoints: List[np.ndarray] = []  # 2D points

        logger.info("CameraCalibrator initialized.")

    def add_frame(self, frame_bgr: np.ndarray) -> bool:
        """
        Adds a frame to the dataset if the chessboard is detected.

        Returns:
            True if corners were found and added; False otherwise.
        """
        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)

        # Prefer the more robust SB detector if available
        if hasattr(cv2, "findChessboardCornersSB"):
            found, corners = cv2.findChessboardCornersSB(gray, self.checkerboard_dims)
        else:
            found, corners = cv2.findChessboardCorners(gray, self.checkerboard_dims, None)

        if not found:
            logger.debug("Chessboard not found in frame.")
            return False

        # Refine corners for subpixel accuracy
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
        corners_refined = cv2.cornerSubPix(
            gray, corners, winSize=(11, 11), zeroZone=(-1, -1), criteria=criteria
        )

        self.objpoints.append(self._objp_template.copy())
        self.imgpoints.append(corners_refined)
        logger.info(f"Accepted calibration frame #{len(self.imgpoints)}")
        return True

    def calibrate(self, image_shape_hw: Tuple[int, int]) -> Optional[Dict[str, np.ndarray]]:
        """
        Calibrates the camera using accumulated frames.

        Args:
            image_shape_hw: (height, width) of images used.

        Returns:
            dict with {'camera_matrix', 'distortion_coefficients', 'rvecs', 'tvecs'} or None on failure.
        """
        if not self.objpoints or not self.imgpoints:
            logger.error("No frames added. Cannot calibrate.")
            return None

        h, w = image_shape_hw
        logger.info(f"Starting calibration with {len(self.imgpoints)} frames on image size {w}x{h}.")

        ok, K, D, rvecs, tvecs = cv2.calibrateCamera(
            self.objpoints, self.imgpoints, (w, h), None, None
        )

        if not ok:
            logger.error("cv2.calibrateCamera failed.")
            return None

        logger.info("Calibration successful.")
        return {
            "camera_matrix": K,
            "distortion_coefficients": D,
            "rvecs": rvecs,
            "tvecs": tvecs,
        }

    def save_calibration(self, data: Dict[str, np.ndarray], path: str = "config/camera_calib.npz") -> None:
        """Saves K and D to .npz."""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        np.savez(path, camera_matrix=data["camera_matrix"], dist_coeffs=data["distortion_coefficients"])
        logger.info(f"Calibration saved to {path}")

    def load_calibration(self, path: str = "config/camera_calib.npz") -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
        """Loads K and D from .npz; returns (K, D) or (None, None) if missing."""
        p = Path(path)
        if not p.exists():
            logger.warning(f"Calibration file not found at {path}")
            return None, None
        d = np.load(p)
        logger.info(f"Loaded calibration from {path}")
        return d.get("camera_matrix"), d.get("dist_coeffs")

    @staticmethod
    def undistort(frame_bgr: np.ndarray, K: np.ndarray, D: np.ndarray) -> np.ndarray:
        """Undistorts a BGR image given intrinsics."""
        return cv2.undistort(frame_bgr, K, D)

