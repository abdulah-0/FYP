"""
Lightweight USB Webcam Streamer for Raspberry Pi 4B (1GB RAM).
Uses `fswebcam` (tiny apt package, no OpenCV needed) to capture JPEG frames
from a USB webcam plugged directly into the Raspberry Pi and POSTs them to
the local Edge Gateway (/api/v1/telemetry/camera/frame).
"""

import argparse
import subprocess
import tempfile
import time
from pathlib import Path
import requests


def main():
    parser = argparse.ArgumentParser(description="Stream USB webcam frames to local Edge Gateway using fswebcam")
    parser.add_argument("--url", default="http://127.0.0.1:8000/api/v1/telemetry/camera/frame", help="Gateway camera endpoint")
    parser.add_argument("--device", default="/dev/video0", help="Video device path (default: /dev/video0)")
    parser.add_argument("--node-id", default="PI_USB_CAM_01", help="Camera node ID")
    parser.add_argument("--interval", type=float, default=3.0, help="Seconds between frames (default: 3.0)")
    args = parser.parse_args()

    tmp_jpg = Path(tempfile.gettempdir()) / "pi_usb_frame.jpg"
    print(f"Streaming USB webcam ({args.device}) -> {args.url} every {args.interval}s (Ctrl+C to stop)")

    frame_index = 0
    try:
        while True:
            cmd = [
                "fswebcam",
                "-d", args.device,
                "-r", "640x480",
                "--no-banner",
                "-q",
                str(tmp_jpg),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            if proc.returncode != 0 or not tmp_jpg.exists():
                print(f"[Warning] fswebcam failed: {proc.stderr.strip() or 'no frame'}")
                time.sleep(args.interval)
                continue

            jpg_bytes = tmp_jpg.read_bytes()
            frame_index += 1
            headers = {
                "Content-Type": "image/jpeg",
                "X-Node-ID": args.node_id,
                "X-Frame-Index": str(frame_index),
            }
            try:
                resp = requests.post(args.url, data=jpg_bytes, headers=headers, timeout=10)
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
        print("\nStopped USB webcam streamer.")


if __name__ == "__main__":
    main()
