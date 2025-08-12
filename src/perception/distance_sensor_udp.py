"""
Simple UDP client for a distance sensor
"""

import socket
import threading
import logging
import re
from typing import Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DistanceSensorClient:
    """
    Receives distance measurements over UDP and stores the latest valid reading.
    """

    def __init__(self, udp_port: int = 12345, min_valid_m: float = 0.01, max_valid_m: float = 0.15, buffer_size: int = 1024):
        """
        Args:
            udp_port: UDP port to listen on.
            min_valid_m: Minimum valid distance in meters (default 0.01 m = 1 cm).
            max_valid_m: Maximum valid distance in meters (default 0.15 m = 15 cm).
            buffer_size: Max UDP packet size.
        """
        self.udp_port = udp_port
        self.min_valid_m = min_valid_m
        self.max_valid_m = max_valid_m
        self.buffer_size = buffer_size

        self.latest_distance: Optional[float] = None
        self.running = True

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("0.0.0.0", self.udp_port))
        logger.info(f"DistanceSensorClient listening on UDP port {self.udp_port}")

        self.thread = threading.Thread(target=self._listen, daemon=True)
        self.thread.start()

    def _listen(self):
        while self.running:
            try:
                data, _ = self.sock.recvfrom(self.buffer_size)
                msg = data.decode(errors="ignore").strip()
                dist = self._parse_distance(msg)

                if dist is not None:
                    if self.min_valid_m <= dist <= self.max_valid_m:
                        self.latest_distance = dist
                        logger.debug(f"Valid distance: {dist:.3f} m")
                    else:
                        logger.debug(f"Ignored out-of-range distance: {dist:.3f} m")
            except Exception as e:
                if self.running:
                    logger.error(f"Error in UDP listener: {e}")

    @staticmethod
    def _parse_distance(msg: str) -> Optional[float]:
        """
        Extract distance in meters from message.
        Supports: "0.05", "5 cm", "Distance: 0.05m", etc.
        """
        m = re.search(r"([-+]?\d*\.?\d+)\s*m\b", msg, re.IGNORECASE)
        if m:
            return float(m.group(1))
        m = re.search(r"\b(\d+)\s*cm\b", msg, re.IGNORECASE)
        if m:
            return float(m.group(1)) / 100.0
        m = re.search(r"([-+]?\d*\.?\d+)", msg)
        if m:
            return float(m.group(1))
        return None

    def get_distance(self) -> Optional[float]:
        """Return the latest valid distance in meters, or None if none received yet."""
        return self.latest_distance

    def shutdown(self):
        """Stop listening and close socket."""
        self.running = False
        try:
            self.sock.close()
        finally:
            logger.info("DistanceSensorClient stopped.")
