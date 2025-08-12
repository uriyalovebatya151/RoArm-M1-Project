"""
YOLOv8 detector with simple API for single-label targeting or best-object detection.
"""

from typing import Dict, Optional, Tuple, List
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import logging
import cv2
import numpy as np
from ultralytics import YOLO

logger = logging.getLogger(__name__)


@dataclass
class Detection:
    label: str
    bbox: Tuple[int, int, int, int]  # (x1, y1, x2, y2)
    confidence: float


class ObjectDetector:
    """
    A YOLOv8 object detector that allows label filtering and bounding box extraction.

    Example:
        det = ObjectDetector("yolov8n.pt")
        result = det.detect(frame_bgr, "cup")
        any_obj = det.detect_any(frame_bgr)
    """

    def __init__(
        self,
        model_path: str,
        device: Optional[str] = None,
        imgsz: int = 640,
    ):
        """
        Args:
            model_path: Path to YOLOv8 .pt weights (or model name like 'yolov8n.pt').
            device: 'cpu' or 'cuda:0' (autodetects if None).
            imgsz: inference image size (square).
        """
        try:
            self.model = YOLO(model_path)
            self.model_path = model_path
            self.device = device  # Ultralytics handles None -> auto
            self.imgsz = imgsz
            logger.info(f"YOLO model loaded from {model_path}")
        except Exception as e:
            logger.error(f"Failed to load YOLO model: {e}")
            raise

    # ------------- Public API -------------

    def detect(
        self,
        frame_bgr: np.ndarray,
        target_label: str,
        draw: bool = True,
        save: bool = False,
        conf: float = 0.25,
        iou: float = 0.45,
    ) -> Optional[Detection]:
        """
        Detect a specific object by name in the frame.

        Returns:
            Detection(label, bbox, confidence) if found, else None.
        """
        # Validate label
        if target_label not in self.model.names.values():
            logger.warning(f"Label '{target_label}' not in model classes.")
            return None

        dets = self._infer(frame_bgr, conf=conf, iou=iou)
        if not dets:
            return None

        # Pick the highest-confidence instance of the target label
        target_hits = [d for d in dets if d.label == target_label]
        if not target_hits:
            logger.info(f"No '{target_label}' detected.")
            return None

        best = max(target_hits, key=lambda d: d.confidence)
        logger.info(
            f"Detected '{best.label}' at {best.bbox} with confidence {best.confidence:.2f}"
        )

        if draw:
            self._draw_one(frame_bgr, best)

        if save:
            self._save_annotated(frame_bgr)

        return best

    def detect_any(
        self,
        frame_bgr: np.ndarray,
        draw: bool = True,
        conf: float = 0.25,
        iou: float = 0.45,
    ) -> Optional[Detection]:
        """
        Detect the most confident object in the frame.

        Returns:
            Detection(label, bbox, confidence) if detected, else None.
        """
        dets = self._infer(frame_bgr, conf=conf, iou=iou)
        if not dets:
            return None

        best = max(dets, key=lambda d: d.confidence)
        logger.info(
            f"Best detection: '{best.label}' at {best.bbox} conf={best.confidence:.2f}"
        )
        if draw:
            self._draw_one(frame_bgr, best)
        return best

    def list_labels(self) -> Dict[int, str]:
        """Return mapping of class indices to label names."""
        return self.model.names

    # ------------- Internals -------------

    def _infer(self, frame_bgr: np.ndarray, conf: float, iou: float) -> List[Detection]:
        """
        Run YOLO inference and return a flat list of Detection objects (all classes).
        """
        try:
            # Ultralytics accepts NumPy BGR directly
            results = self.model.predict(
                source=frame_bgr,
                imgsz=self.imgsz,
                conf=conf,
                iou=iou,
                device=self.device,
                verbose=False,
            )
            r0 = results[0]
            boxes = r0.boxes
            if boxes is None or len(boxes) == 0:
                return []

            dets: List[Detection] = []
            for b in boxes:
                cls_id = int(b.cls.item())
                label = self.model.names.get(cls_id, str(cls_id))
                confidence = float(b.conf.item())
                x1, y1, x2, y2 = map(int, b.xyxy[0].tolist())
                dets.append(Detection(label=label, bbox=(x1, y1, x2, y2), confidence=confidence))

            # Sort by confidence high->low
            dets.sort(key=lambda d: d.confidence, reverse=True)
            return dets

        except Exception as e:
            logger.error(f"Inference error: {e}")
            return []

    @staticmethod
    def _draw_one(img: np.ndarray, d: Detection, color: Tuple[int, int, int] = (0, 255, 0)) -> None:
        """Draw a single detection on the image (mutates img)."""
        x1, y1, x2, y2 = d.bbox
        cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
        cv2.putText(
            img,
            f"{d.label} {d.confidence:.2f}",
            (x1, max(10, y1 - 8)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            color,
            2,
            cv2.LINE_AA,
        )

    @staticmethod
    def _save_annotated(img: np.ndarray, out_dir: str = "detections") -> str:
        """Save the annotated frame to disk and return the path."""
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        path = str(Path(out_dir) / f"detection_{ts}.jpg")
        cv2.imwrite(path, img)
        logger.info(f"Saved annotated image to: {path}")
        return path

