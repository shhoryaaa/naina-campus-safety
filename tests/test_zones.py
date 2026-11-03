import datetime as dt
from src.zones import ZoneMonitor, point_in_polygon

SQ = [(0, 0), (100, 0), (100, 100), (0, 100)]
Z = {"id": 1, "name": "Lab", "polygon": SQ, "severity": "high", "max_occupancy": 1, "restricted": True}
IN, OUT = (40, 40, 60, 60), (300, 300, 320, 320)
T0 = dt.datetime(2026, 1, 5, 12, 0, 0)


def test_point_in_polygon():
    assert point_in_polygon((50, 50), SQ) and not point_in_polygon((150, 50), SQ)


def test_entry_exit():
    m = ZoneMonitor([Z], cooldown=0)
    ev, c = m.update([(1, IN)], T0)
    assert [e["category"] for e in ev] == ["zone_entry"] and c[1] == 1
    ev, c = m.update([(1, OUT)], T0 + dt.timedelta(seconds=1))
    assert [e["category"] for e in ev] == ["zone_exit"] and c[1] == 0


def test_duplicate_alert_suppressed():
    m = ZoneMonitor([Z], cooldown=30)
    assert m.update([(1, IN)], T0)[0]
    m.update([(1, OUT)], T0 + dt.timedelta(seconds=1))
    cats = [e["category"] for e in m.update([(2, IN)], T0 + dt.timedelta(seconds=2))[0]]
    assert "zone_entry" not in cats


def test_occupancy_threshold_and_dwell():
    m = ZoneMonitor([Z], cooldown=0, dwell=5)
    m.update([(1, IN), (2, IN)], T0)
    cats = [e["category"] for e in m.update([(1, IN), (2, IN)], T0 + dt.timedelta(seconds=6))[0]]
    assert "crowd_threshold" in cats and "zone_occupied" in cats


def test_after_hours():
    z = {**Z, "op_start": "08:00", "op_end": "18:00"}
    m = ZoneMonitor([z], cooldown=0)
    ev, _ = m.update([(1, IN)], T0.replace(hour=23))
    assert any(e["category"] == "after_hours_occupancy" and e["severity"] == "high" for e in ev)
    assert not any(e["category"] == "after_hours_occupancy" for e in ZoneMonitor([z], 0).update([(1, IN)], T0)[0])


def test_events_never_contain_track_ids():
    ev, _ = ZoneMonitor([Z], cooldown=0).update([(987654, IN)], T0)
    assert all("987654" not in str(e) for e in ev)
