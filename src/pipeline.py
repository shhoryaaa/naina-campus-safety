"""Frame loop: detect -> track -> zones -> events/snapshots -> annotated frame."""
import time
from collections import defaultdict, deque
import cv2
import numpy as np
from . import db
from .detector import PersonTracker


class SourceError(Exception):
    pass


def draw(frame, tracks, zones, trails, counts):
    ov = frame.copy()
    for z in zones:
        pts = np.array(z["polygon"]).astype("int32")
        cv2.fillPoly(ov, [pts], (60, 60, 220) if z.get("restricted", True) else (200, 140, 40))
        cv2.putText(ov, f"{z['name']}: {counts.get(z['id'], 0)}", tuple(int(v) for v in pts[0]),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    frame = cv2.addWeighted(ov, 0.25, frame, 0.75, 0)
    for tid, (x1, y1, x2, y2), c in tracks:
        cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (255, 170, 60), 2)
        cv2.putText(frame, f"#{tid} {c:.2f}", (int(x1), int(y1) - 6),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 170, 60), 1, cv2.LINE_AA)
        pts = list(trails[tid])
        for a, b in zip(pts, pts[1:]):
            cv2.line(frame, a, b, (255, 220, 120), 1)
    return frame


def run(source, camera_id, conf, settings, tracker=None, max_frames=None):
    from .zones import ZoneMonitor
    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        raise SourceError(f"Cannot open source: {source}")
    tracker = tracker or PersonTracker(conf=conf, track_buffer=int(settings["track_buffer"]))
    zones = [z for z in db.list_zones() if z["camera_id"] in (None, camera_id)]
    mon, scaled = None, []
    trails, seen = defaultdict(lambda: deque(maxlen=30)), {}
    n = used = 0
    last_snap, t0 = 0.0, time.time()
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            n += 1
            if n % int(settings["frame_skip"]):
                continue
            used += 1
            h, w = frame.shape[:2]
            if mon is None:
                scaled = [{**z, "polygon": [(x * w, y * h) for x, y in z["polygon"]]} for z in zones]
                mon = ZoneMonitor(scaled, int(settings["cooldown"]), int(settings["dwell"]))
            tracks = tracker.process(frame)
            for tid, box, _ in tracks:
                trails[tid].append((int((box[0] + box[2]) / 2), int(box[3])))
                seen[tid] = used
            for tid in [k for k, v in seen.items() if used - v > 90]:  # expire stale IDs
                seen.pop(tid), trails.pop(tid, None)
            evs, counts = mon.update([(i, b) for i, b, _ in tracks])
            ce = mon.crowd(len(tracks), int(settings["crowd_threshold"]))
            for e in evs + ([ce] if ce else []):
                db.add_event(camera_id, e["zone_id"], e["category"], e["severity"], e["description"])
            if time.time() - last_snap > 5:
                last_snap = time.time()
                db.add_snapshot(camera_id, None, len(tracks))
                for zid, c in counts.items():
                    db.add_snapshot(camera_id, zid, c)
            fps = used / max(time.time() - t0, 1e-6)
            img = cv2.cvtColor(draw(frame, tracks, scaled, trails, counts), cv2.COLOR_BGR2RGB)
            yield img, {"fps": fps, "people": len(tracks), "counts": counts, "events": len(evs)}
            if max_frames and used >= max_frames:
                break
        if n == 0:
            raise SourceError("Source opened but produced no frames (corrupted file?)")
    finally:
        cap.release()
        tracker.reset()  # session over: all temporary IDs discarded
