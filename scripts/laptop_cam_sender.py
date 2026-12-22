"""
Laptop Webcam Streamer for Forest Fire Guardian.
Captures JPEG frames from the laptop's built-in (or USB) webcam and POSTs them
over Wi-Fi to the Raspberry Pi Edge Gateway (/api/v1/telemetry/camera/frame),
acting as a drop-in replacement for the ESP32-CAM camera feed.
"""

import argparse
import time
import cv2
import requests


def main():
    parser = argparse.ArgumentParser(description="Stream laptop webcam frames to Raspberry Pi Edge Gateway")
    parser.add_argument("--host", default="192.168.137.24", help="Raspberry Pi IP or tunnel URL (default: 192.168.137.24)")
    parser.add_argument("--port", type=int, default=8000, help="Gateway port (default: 8000)")
    parser.add_argument("--node-id", default="LAPTOP_CAM_01", help="Camera node ID")
    parser.add_argument("--interval", type=float, default=3.0, help="Seconds between frames (default: 3.0)")
    parser.add_argument("--camera-index", type=int, default=0, help="OpenCV camera index (default: 0)")
    parser.add_argument("--preview", action="store_true", help="Show local webcam preview window")
    args = parser.parse_args()

    if args.host.startswith("http://") or args.host.startswith("https://"):
        url = f"{args.host.rstrip('/')}/api/v1/telemetry/camera/frame"
    else:
        url = f"http://{args.host}:{args.port}/api/v1/telemetry/camera/frame"

    cap = cv2.VideoCapture(args.camera_index)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open laptop webcam (index={args.camera_index}).")

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    print(f"Streaming laptop webcam -> {url} every {args.interval}s (Ctrl+C to stop)")
    frame_index = 0

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("[Warning] Failed to read frame from webcam. Retrying...")
                time.sleep(1.0)
                continue

            if args.preview:
                cv2.imshow("Laptop Cam -> Forest Fire Guardian", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

            ok, encoded = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
            if not ok:
                continue

            frame_index += 1
            headers = {
                "Content-Type": "image/jpeg",
                "X-Node-ID": args.node_id,
                "X-Frame-Index": str(frame_index),
            }
            try:
                resp = requests.post(url, data=encoded.tobytes(), headers=headers, timeout=10)
                if resp.status_code == 200:
                    data = resp.json()
                    print(
                        f"[Frame #{frame_index}] 200 OK | "
                        f"Label={data.get('predicted_label')} "
                        f"({data.get('confidence', 0) * 100:.1f}%) | "
                        f"VisionScore={data.get('vision_score')} | "
                        f"Latency={data.get('latency_ms')}ms"
                    )
                else:
                    print(f"[Frame #{frame_index}] HTTP {resp.status_code}: {resp.text[:120]}")
            except Exception as err:
                print(f"[Frame #{frame_index}] POST failed: {err}")

            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nStopped webcam streamer.")
    finally:
        cap.release()
        if args.preview:
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
