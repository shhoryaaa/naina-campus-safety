"""YOLO person detection + ByteTrack (via Ultralytics). Tracking is anonymous:
IDs are temporary, per-session, and ReID/appearance matching is not used."""
import numpy as np
from . import config


def _np(x):
    x = x.cpu() if hasattr(x, "cpu") else x
    return x.numpy() if hasattr(x, "numpy") else np.asarray(x)


class PersonTracker:
    def __init__(self, weights=None, conf=0.35, track_buffer=30, model=None):
        if model is None:
            from ultralytics import YOLO  # lazy import keeps tests torch-free
            model = YOLO(weights or config.WEIGHTS)
        self.model, self.conf = model, conf
        cfg = config.ROOT / "data" / "bytetrack_naina.yaml"
        cfg.parent.mkdir(parents=True, exist_ok=True)
        cfg.write_text(
            "tracker_type: bytetrack\ntrack_high_thresh: 0.25\ntrack_low_thresh: 0.1\n"
            f"new_track_thresh: 0.25\ntrack_buffer: {int(track_buffer)}\nmatch_thresh: 0.8\n"
            "fuse_score: True\n")
        self.cfg = str(cfg)

    def process(self, frame):
        """Return list of (track_id, (x1,y1,x2,y2), confidence). Person class only."""
        r = self.model.track(frame, persist=True, classes=[0], conf=self.conf,
                             tracker=self.cfg, verbose=False)[0]
        if r.boxes is None or r.boxes.id is None:
            return []
        xyxy, ids, cf = _np(r.boxes.xyxy), _np(r.boxes.id).astype(int), _np(r.boxes.conf)
        return [(int(i), tuple(float(v) for v in b), float(c)) for b, i, c in zip(xyxy, ids, cf)]

    def reset(self):
        """End of camera session: drop tracker state so every ID is discarded."""
        self.model.predictor = None
