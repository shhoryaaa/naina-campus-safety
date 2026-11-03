"""SYNTHETIC demonstration data. Every row is tagged source='synthetic' and is NOT a detection."""
import datetime as dt
import numpy as np
from . import db

SAMPLE_ZONES = [  # configurable demo examples, not claims about a real institution
    ("Laboratory (restricted)", [[.05, .5], [.35, .5], [.35, .95], [.05, .95]], "high", 3, True, "08:00", "18:00"),
    ("Administrative block", [[.4, .1], [.7, .1], [.7, .4], [.4, .4]], "medium", 6, True, "09:00", "17:00"),
    ("Equipment storage", [[.75, .5], [.95, .5], [.95, .8], [.75, .8]], "high", 2, True, "08:00", "18:00"),
    ("Emergency exit", [[.45, .75], [.6, .75], [.6, .98], [.45, .98]], "critical", 4, True, None, None),
    ("Campus perimeter", [[.0, .0], [.35, .0], [.35, .3], [.0, .3]], "low", 15, False, "06:00", "22:00"),
]


def seed_zones():
    if db.list_zones():
        return
    for n, poly, sev, lim, restr, a, b in SAMPLE_ZONES:
        db.save_zone(dict(name=n, polygon=poly, severity=sev, max_occupancy=lim, restricted=restr, op_start=a, op_end=b))


def generate(days=7, seed=42):
    rng = np.random.default_rng(seed)
    cam = db.get_or_create_camera("Demo Camera (synthetic)", "synthetic")["id"]
    zones = db.list_zones()
    cats = [("zone_entry", "medium"), ("zone_exit", "info"), ("crowd_threshold", "medium"),
            ("after_hours_occupancy", "high"), ("zone_occupied", "medium")]
    now = dt.datetime.now().replace(minute=0, second=0, microsecond=0)
    for d in range(days):
        for h in range(24):
            t0 = now - dt.timedelta(days=d, hours=h)
            base = 25 * np.exp(-((t0.hour - 13) ** 2) / 40) if 7 <= t0.hour <= 21 else 1
            for k in range(4):
                db.add_snapshot(cam, None, int(rng.poisson(base)), "synthetic", t0 + dt.timedelta(minutes=15 * k))
                z = zones[int(rng.integers(len(zones)))]
                db.add_snapshot(cam, z["id"], int(rng.poisson(base / 8)), "synthetic", t0 + dt.timedelta(minutes=15 * k))
            for _ in range(int(rng.poisson(0.4 + base / 10))):
                z = zones[int(rng.integers(len(zones)))]
                c, sev = cats[int(rng.integers(len(cats)))]
                if c == "after_hours_occupancy" and 8 <= t0.hour <= 18:
                    c, sev = "zone_entry", "medium"
                db.add_event(cam, z["id"], c, sev, f"[SYNTHETIC] {c.replace('_', ' ')} in {z['name']}",
                             "synthetic", t0 + dt.timedelta(minutes=int(rng.integers(60))))
