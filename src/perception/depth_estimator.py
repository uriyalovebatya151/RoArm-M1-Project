"""
Minimal MiDaS-based depth estimation helper.

- Loads MiDaS via torch.hub (default: 'MiDaS_small' for CPU).
- Proper MiDaS transforms and postprocess back to original image size.
- One main method: estimate(pil_img, bounding_box=None, return_full_map=False)
"""

from typing import Optional, Tuple, Union
import logging

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DepthEstimator:
    """
    Uses a pre-trained MiDaS model to estimate relative depth from an RGB image.

    Notes
    -----
    - MiDaS outputs RELATIVE depth (inverse-depth-ish). Values are comparable
      within a single frame, not across different scenes without calibration.
    - We upsample the prediction back to the input image size so that bounding
      boxes from your detector map 1:1 to the depth map pixels.
    """

    def __init__(self, model_type: str = "MiDaS_small", device: Optional[str] = "cpu"):
        """
        Args:
            model_type: One of MiDaS hub names (e.g., 'MiDaS_small', 'DPT_Large', 'DPT_Hybrid').
                        For CPU-only, 'MiDaS_small' is recommended.
            device: 'cpu' or 'cuda' (if available). Defaults to 'cpu'.
        """
        self.device = torch.device(device if device else ("cuda" if torch.cuda.is_available() else "cpu"))

        try:
            logger.info(f"Loading MiDaS model: {model_type} on {self.device}")
            self.model = torch.hub.load("intel-isl/MiDaS", model_type).to(self.device).eval()

            # Use MiDaS' official preprocessing transforms
            transforms = torch.hub.load("intel-isl/MiDaS", "transforms")
            if model_type in ("DPT_Large", "DPT_Hybrid", "dinov2"):
                self.transform = transforms.dpt_transform
            else:
                self.transform = transforms.small_transform

            logger.info("MiDaS model loaded.")
        except Exception as e:
            logger.error(f"Failed to load MiDaS ({model_type}): {e}")
            raise

    def estimate(
        self,
        pil_img: Image.Image,
        bounding_box: Optional[Tuple[int, int, int, int]] = None,
        return_full_map: bool = False,
    ) -> Union[float, np.ndarray, Tuple[Optional[float], Optional[np.ndarray]]]:
        """
        Estimate relative depth. Optionally compute the mean depth inside a bounding box.

        Args:
            pil_img: Input image (PIL, RGB).
            bounding_box: Optional (x1, y1, x2, y2) in ORIGINAL image coordinates.
            return_full_map: If True, also return the full depth map (H x W) as float32.

        Returns:
            If bounding_box is given:
                - average_depth (float or None)  [and depth_map if return_full_map]
            If not:
                - depth_map (np.ndarray) if return_full_map, else raises ValueError.
        """
        try:
            orig_w, orig_h = pil_img.size
            # Preprocess
            input_batch = self.transform(pil_img).to(self.device).unsqueeze(0)

            with torch.no_grad():
                pred = self.model(input_batch)
                # Some MiDaS variants return dicts
                if isinstance(pred, dict) and "out" in pred:
                    pred = pred["out"]

                # Resize to original image size (H, W)
                pred = F.interpolate(
                    pred.unsqueeze(1),
                    size=(orig_h, orig_w),
                    mode="bicubic",
                    align_corners=False,
                ).squeeze(1).squeeze(0)

            depth_map = pred.detach().cpu().float().numpy()

            if bounding_box is not None:
                x1, y1, x2, y2 = bounding_box
                # Clamp to image bounds
                x1, y1 = max(0, x1), max(0, y1)
                x2, y2 = min(orig_w, x2), min(orig_h, y2)
                if x2 <= x1 or y2 <= y1:
                    logger.warning("Invalid bounding box (empty area) after clamping.")
                    return (None, depth_map) if return_full_map else None

                region = depth_map[y1:y2, x1:x2]
                avg_depth = float(np.mean(region)) if region.size > 0 else None

                if return_full_map:
                    return avg_depth, depth_map.astype(np.float32)
                return avg_depth

            # No bbox: return map if requested
            if return_full_map:
                return depth_map.astype(np.float32)

            raise ValueError("No bounding_box provided and return_full_map=False; nothing to return.")

        except Exception as e:
            logger.error(f"Depth estimation failed: {e}")
            return (None, None) if return_full_map else None

    @staticmethod
    def normalize_for_viz(depth_map: np.ndarray) -> np.ndarray:
        """
        Normalize a depth map to 0..255 uint8 for visualization (min-max).
        """
        dm = depth_map.astype(np.float32)
        dmin, dmax = float(np.min(dm)), float(np.max(dm))
        if dmax <= dmin + 1e-6:
            return np.zeros_like(dm, dtype=np.uint8)
        dm = (dm - dmin) / (dmax - dmin)
        return (dm * 255.0).clip(0, 255).astype(np.uint8)

