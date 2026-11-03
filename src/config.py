"""Central configuration. Environment variables override defaults."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_URL = os.getenv("NAINA_DB_URL", f"sqlite:///{ROOT / 'data' / 'naina.db'}")
WEIGHTS = os.getenv("NAINA_WEIGHTS", "yolov8n.pt")
DEMO_VIDEO = ROOT / "data" / "demo" / "demo.mp4"
UPLOAD_DIR = ROOT / "data" / "uploads"
SEVERITIES = ["info", "low", "medium", "high", "critical"]

DEFAULTS = {
    "conf": 0.35, "track_buffer": 30, "frame_skip": 2, "cooldown": 30,
    "dwell": 5, "crowd_threshold": 10, "retention_days": 30,
    "op_start": "08:00", "op_end": "20:00", "store_video": False,
}


def validate(s: dict) -> dict:
    """Raise ValueError on invalid settings; return cleaned copy."""
    s = {**DEFAULTS, **s}
    if not 0.05 <= float(s["conf"]) <= 0.95:
        raise ValueError("conf must be between 0.05 and 0.95")
    for k in ("track_buffer", "frame_skip", "cooldown", "dwell", "crowd_threshold", "retention_days"):
        if int(s[k]) < 1:
            raise ValueError(f"{k} must be >= 1")
    for k in ("op_start", "op_end"):
        h, m = str(s[k]).split(":")
        if not (0 <= int(h) < 24 and 0 <= int(m) < 60):
            raise ValueError(f"{k} must be HH:MM")
    if s["store_video"]:
        raise ValueError("Raw video retention is disabled by design (see docs/privacy.md)")
    return s
