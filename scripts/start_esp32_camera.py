import argparse
import cv2

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--ip', default="192.168.221.138:81/stream", help='Static IP of ESP32-CAM')
    args = parser.parse_args()

    url = f"http://{args.ip}"
    print(f"[📷 ESP32-CAM Stream URL]: {url}")

    cap = cv2.VideoCapture(url)

    if not cap.isOpened():
        print("[❌] Failed to connect to the ESP32-CAM stream.")
        return

    print("[✅] Connected! Press 'q' to quit.")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("[⚠️] Failed to grab frame")
            break

        cv2.imshow("ESP32-CAM Live", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            print("[👋] Quitting stream.")
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()


