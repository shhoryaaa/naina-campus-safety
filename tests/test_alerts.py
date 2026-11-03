import datetime as dt
from src.zones import ZoneMonitor


def test_crowd_alert_and_cooldown():
    m = ZoneMonitor([], cooldown=30)
    t = dt.datetime(2026, 1, 5, 12)
    assert m.crowd(5, 10, t) is None
    assert m.crowd(12, 10, t)["category"] == "crowd_threshold"
    assert m.crowd(12, 10, t + dt.timedelta(seconds=5)) is None
    assert m.crowd(12, 10, t + dt.timedelta(seconds=40)) is not None
