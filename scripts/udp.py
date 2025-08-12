import socket
#sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
#sock.bind(("0.0.0.0", 12345))
print("📡 Listening for UDP on port 12345...")
#while True:
   # data, addr = sock.recvfrom(1024)
    #print(f"check: {data}")
    #print(f"📨 From {addr}: {data.decode().strip()}")
    


import socket
import threading
import logging
import re

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class UDP:
    """
    A client for receiving distance measurements from a UDP-based ESP32 sensor.
    It listens in the background and provides the latest value on demand.
    """

    def __init__(self, udp_port=12345, min_valid=0.02, max_valid=4.0, buffer_size=1024):
        """
        Initializes the UDP listener for distance sensor data.

        Args:
            udp_port (int): Port to listen for UDP messages.
            min_valid (float): Minimum valid distance in meters.
            max_valid (float): Maximum valid distance in meters.
            buffer_size (int): Maximum size of each UDP packet to receive.
        """
        self.udp_port = udp_port
        self.min_valid = min_valid
        self.max_valid = max_valid
        self.buffer_size = buffer_size
        self.latest_distance = None
        self.running = True

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("0.0.0.0", self.udp_port))
        logger.info(f"Listening for UDP data on port {self.udp_port}")

        self.thread = threading.Thread(target=self._listen, daemon=True)
        self.thread.start()

    def _listen(self):
        while self.running:
            try:
                data, _ = self.sock.recvfrom(self.buffer_size)
                message = data.decode().strip()
                distance = self._parse_distance(message)

                if distance is not None:
                    if self.min_valid <= distance <= self.max_valid:
                        self.latest_distance = distance
                        logger.debug(f"Received valid distance: {distance:.2f} m")
                    else:
                        logger.warning(f"Distance {distance} m out of valid range.")
                else:
                    logger.debug(f"Could not parse distance from message: '{message}'")
            except Exception as e:
                logger.error(f"Error in UDP listener: {e}")

    def _parse_distance(self, msg):
        """
        Parses a string and extracts a distance in meters.
        Supports formats like 'Distance: 30cm' or '0.3' (meters).
        """
        match = re.search(r"(\d+\.\d+)", msg)
        if match:
            return float(match.group(1))
        match = re.search(r"(\d+)\s*cm", msg, re.IGNORECASE)
        if match:
            return float(match.group(1)) / 100.0
        return None

    def get_distance(self):
        """
        Returns the latest received distance value (in meters), or None if no data received.
        """
        return self.latest_distance

    def shutdown(self):
        """
        Stops the UDP listener cleanly.
        """
        self.running = False
        self.sock.close()
        logger.info("UDP listener shut down.")


