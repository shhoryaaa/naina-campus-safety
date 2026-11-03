import datetime as dt
import pytest
from src import db, analytics


@pytest.fixture()
def fresh(tmp_path):
    db.reset_engine(f"sqlite:///{tmp_path / 't.db'}")
    db.init_db()
    return db


def test_crud_and_alerts(fresh):
    cam = db.get_or_create_camera("C1", "x")["id"]
    zid = db.save_zone(dict(name="Lab", polygon=[[0, 0], [1, 0], [1, 1]], severity="high"))
    assert db.list_zones()[0]["polygon"][1] == [1, 0]
    db.save_zone(dict(id=zid, name="Lab2", polygon=[[0, 0], [1, 0], [1, 1]]))
    assert db.list_zones()[0]["name"] == "Lab2"
    eid = db.add_event(cam, zid, "zone_entry", "high", "Person entered Lab2")
    db.add_event(cam, zid, "zone_exit", "info", "Person left Lab2")
    df = db.events_df()
    assert len(df) == 2 and df["resolved"].sum() == 0
    db.resolve_event(eid)
    assert db.events_df(severity=["high"])["resolved"].iloc[0]
    db.delete_zone(zid)
    assert db.list_zones() == []


def test_settings_and_purge(fresh):
    db.set_setting("conf", 0.5)
    assert db.get_settings()["conf"] == 0.5
    cam = db.get_or_create_camera("C1")["id"]
    db.add_event(cam, None, "x", "info", "old", ts=dt.datetime.now() - dt.timedelta(days=90))
    db.purge_older_than(30)
    assert db.events_df().empty


def test_csv_export(fresh):
    cam = db.get_or_create_camera("C1")["id"]
    db.add_event(cam, None, "crowd_threshold", "medium", "busy", source="synthetic")
    csv = analytics.events_csv(db.events_df()).decode()
    assert csv.startswith("id,timestamp") and "synthetic" in csv
