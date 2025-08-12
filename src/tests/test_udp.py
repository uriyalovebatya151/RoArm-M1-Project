# test_listener.py
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from perception.distance_sensor_udp import DistanceSensorClient
import time

sensor = DistanceSensorClient(udp_port=12345)

while True:
    dist = sensor.get_distance()
    if dist is not None:
        print(f"📏 Distance: {dist:.2f} m")
    else:
        print("❌ No distance received yet.")
    time.sleep(1)
