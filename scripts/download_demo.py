"""Download demo video + YOLO weights. Verify the video licence yourself before redistributing."""
import sys, pathlib, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[1]
URL = "https://github.com/intel-iot-devkit/sample-videos/raw/master/person-bicycle-car-detection.mp4"
dst = ROOT / "data" / "demo" / "demo.mp4"
try:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists():
        urllib.request.urlretrieve(URL, dst)
    print("Demo video:", dst, f"({dst.stat().st_size // 1024} KB)")
except Exception as e:
    print("Video download failed:", e, "- upload your own video in Live Monitoring.")
try:
    from ultralytics import YOLO
    YOLO("yolov8n.pt"); print("Weights ready (yolov8n.pt)")
except Exception as e:
    print("Weights download failed:", e)
