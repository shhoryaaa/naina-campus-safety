"""Polygon zone monitoring: entry, exit, occupancy, crowd and after-hours events.
Events describe observable facts only and never contain track IDs."""
import datetime as dt
import time
import cv2
import numpy as np
from .config import SEVERITIES


def point_in_polygon(pt, polygon) -> bool:
    poly = np.array(polygon, dtype=np.float32)
    return cv2.pointPolygonTest(poly, (float(pt[0]), float(pt[1])), False) >= 0


def _sev_max(a, b):
    return max(a, b, key=SEVERITIES.index)


class ZoneMonitor:
    def __init__(self, zones, cooldown=30, dwell=5):
        self.zones, self.cooldown, self.dwell = zones, cooldown, dwell
        self.inside, self.since, self.last = {}, {}, {}

    @staticmethod
    def in_hours(zone, ts: dt.datetime) -> bool:
        s, e = zone.get("op_start"), zone.get("op_end")
        if not s or not e:
            return True
        now = ts.strftime("%H:%M")
        return s <= now <= e if s <= e else (now >= s or now <= e)

    def _emit(self, key, ts, zone_id, category, severity, text):
        if ts - self.last.get(key, -1e18) < self.cooldown:
            return None  # duplicate suppression
        self.last[key] = ts
        return {"zone_id": zone_id, "category": category, "severity": severity, "description": text}

    def update(self, tracks, now=None):
        """tracks: iterable of (track_id, (x1,y1,x2,y2)). Returns (events, {zone_id: count})."""
        stamp = now or dt.datetime.now()
        t = stamp.timestamp()
        events, counts = [], {}
        for z in self.zones:
            if not z.get("enabled", True):
                continue
            zid, name, sev = z["id"], z["name"], z.get("severity", "medium")
            cur = {i for i, b in tracks if point_in_polygon(((b[0] + b[2]) / 2, b[3]), z["polygon"])}
            prev = self.inside.get(zid, set())
            counts[zid] = len(cur)
            out = []
            if cur - prev:
                out.append(self._emit((zid, "entry"), t, zid, "zone_entry",
                                      sev if z.get("restricted", True) else "info", f"Person entered {name}"))
            if prev - cur:
                out.append(self._emit((zid, "exit"), t, zid, "zone_exit", "info", f"Person left {name}"))
            if cur:
                self.since.setdefault(zid, t)
                if t - self.since[zid] >= self.dwell and z.get("restricted", True):
                    out.append(self._emit((zid, "occ"), t, zid, "zone_occupied", sev,
                                          f"{name} continuously occupied ({len(cur)} person(s))"))
                if not self.in_hours(z, stamp):
                    out.append(self._emit((zid, "ah"), t, zid, "after_hours_occupancy",
                                          _sev_max(sev, "high"), f"{name} occupied outside operating hours"))
            else:
                self.since.pop(zid, None)
            lim = z.get("max_occupancy")
            if lim and len(cur) > lim:
                out.append(self._emit((zid, "crowd"), t, zid, "crowd_threshold", _sev_max(sev, "medium"),
                                      f"{name} occupancy {len(cur)} exceeds limit {lim}"))
            self.inside[zid] = cur
            events += [e for e in out if e]
        return events, counts

    def crowd(self, total, threshold, now=None):
        t = (now or dt.datetime.now()).timestamp()
        if total > threshold:
            return self._emit(("all", "crowd"), t, None, "crowd_threshold", "medium",
                              f"Camera view shows {total} people (threshold {threshold})")
