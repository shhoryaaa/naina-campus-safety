"""SQLAlchemy models + CRUD. No biometric data or persistent identities are stored."""
import datetime as dt
import json
from contextlib import contextmanager
import pandas as pd
from sqlalchemy import (Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, String,
                        Text, create_engine, delete, select)
from sqlalchemy.orm import declarative_base, sessionmaker
from . import config

Base = declarative_base()
SCHEMA_VERSION = 1


def _now():
    return dt.datetime.now()


class Camera(Base):
    __tablename__ = "cameras"
    id = Column(Integer, primary_key=True)
    name = Column(String(80), unique=True, nullable=False)
    source = Column(String(255), default="")
    status = Column(String(20), default="idle")
    created_at = Column(DateTime, default=_now)


class Zone(Base):
    __tablename__ = "zones"
    id = Column(Integer, primary_key=True)
    camera_id = Column(Integer, ForeignKey("cameras.id"), nullable=True)
    name = Column(String(80), nullable=False)
    polygon = Column(Text, nullable=False)  # JSON [[x,y],...] normalised 0..1
    severity = Column(String(10), default="medium")
    max_occupancy = Column(Integer, nullable=True)
    restricted = Column(Boolean, default=True)
    op_start = Column(String(5), nullable=True)
    op_end = Column(String(5), nullable=True)
    enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, default=_now)


class SecurityEvent(Base):
    __tablename__ = "security_events"
    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, default=_now, index=True)
    camera_id = Column(Integer, ForeignKey("cameras.id"), index=True)
    zone_id = Column(Integer, ForeignKey("zones.id"), nullable=True)
    category = Column(String(40), index=True)
    severity = Column(String(10), index=True)
    description = Column(Text)
    resolved = Column(Boolean, default=False)
    source = Column(String(12), default="detection")  # 'detection' | 'synthetic'


class OccupancySnapshot(Base):
    __tablename__ = "occupancy_snapshots"
    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, default=_now, index=True)
    camera_id = Column(Integer, ForeignKey("cameras.id"))
    zone_id = Column(Integer, ForeignKey("zones.id"), nullable=True)
    count = Column(Integer, default=0)
    source = Column(String(12), default="detection")
    __table_args__ = (Index("ix_occ_cam_time", "camera_id", "timestamp"),)


class Alert(Base):
    __tablename__ = "alerts"
    id = Column(Integer, primary_key=True)
    event_id = Column(Integer, ForeignKey("security_events.id"), index=True)
    timestamp = Column(DateTime, default=_now)
    message = Column(Text)
    acknowledged = Column(Boolean, default=False)


class ApplicationSettings(Base):
    __tablename__ = "application_settings"
    key = Column(String(60), primary_key=True)
    value = Column(Text)


_engine = _Session = None


def reset_engine(url=None):
    global _engine, _Session
    _engine = create_engine(url or config.DB_URL, future=True)
    _Session = sessionmaker(_engine, expire_on_commit=False)
    return _engine


def get_engine():
    if _engine is None:
        (config.ROOT / "data").mkdir(exist_ok=True)
        reset_engine()
    return _engine


@contextmanager
def session_scope():
    get_engine()
    s = _Session()
    try:
        yield s
        s.commit()
    except Exception:
        s.rollback()
        raise
    finally:
        s.close()


def init_db():
    """Create missing tables. Schema changes: bump SCHEMA_VERSION and see docs/database.md."""
    Base.metadata.create_all(get_engine())
    if get_setting("schema_version") is None:
        set_setting("schema_version", SCHEMA_VERSION)


def _d(o):
    return {c.name: getattr(o, c.name) for c in o.__table__.columns}


def get_or_create_camera(name, source=""):
    with session_scope() as s:
        c = s.scalar(select(Camera).where(Camera.name == name))
        if not c:
            c = Camera(name=name, source=source)
            s.add(c)
            s.flush()
        else:
            c.source = source or c.source
        return _d(c)


def list_cameras():
    with session_scope() as s:
        return [_d(c) for c in s.scalars(select(Camera).order_by(Camera.id))]


def set_camera_status(cid, status):
    with session_scope() as s:
        s.get(Camera, cid).status = status


def save_zone(d):
    d = {**d, "polygon": json.dumps(d["polygon"])}
    with session_scope() as s:
        z = s.get(Zone, d["id"]) if d.get("id") else None
        if z is None:
            z = Zone(**{k: v for k, v in d.items() if k != "id"})
            s.add(z)
        else:
            for k, v in d.items():
                setattr(z, k, v)
        s.flush()
        return z.id


def list_zones():
    with session_scope() as s:
        out = []
        for z in s.scalars(select(Zone).order_by(Zone.id)):
            r = _d(z)
            r["polygon"] = json.loads(r["polygon"])
            out.append(r)
        return out


def delete_zone(zid):
    with session_scope() as s:
        s.execute(delete(Zone).where(Zone.id == zid))


def add_event(camera_id, zone_id, category, severity, description, source="detection", ts=None):
    with session_scope() as s:
        e = SecurityEvent(camera_id=camera_id, zone_id=zone_id, category=category, severity=severity,
                          description=description, source=source, timestamp=ts or _now())
        s.add(e)
        s.flush()
        if severity in ("medium", "high", "critical"):
            s.add(Alert(event_id=e.id, message=description, timestamp=e.timestamp))
        return e.id


def resolve_event(eid, resolved=True):
    with session_scope() as s:
        s.get(SecurityEvent, eid).resolved = resolved


def add_snapshot(camera_id, zone_id, count, source="detection", ts=None):
    with session_scope() as s:
        s.add(OccupancySnapshot(camera_id=camera_id, zone_id=zone_id, count=count,
                                source=source, timestamp=ts or _now()))


def events_df(start=None, end=None, camera=None, zone=None, severity=None, category=None, source=None):
    q = (select(SecurityEvent.id, SecurityEvent.timestamp, Camera.name.label("camera"),
                Zone.name.label("zone"), SecurityEvent.category, SecurityEvent.severity,
                SecurityEvent.description, SecurityEvent.resolved, SecurityEvent.source)
         .join(Camera, Camera.id == SecurityEvent.camera_id, isouter=True)
         .join(Zone, Zone.id == SecurityEvent.zone_id, isouter=True)
         .order_by(SecurityEvent.timestamp.desc()))
    if start: q = q.where(SecurityEvent.timestamp >= start)
    if end: q = q.where(SecurityEvent.timestamp < end)
    if camera: q = q.where(Camera.name.in_(camera))
    if zone: q = q.where(Zone.name.in_(zone))
    if severity: q = q.where(SecurityEvent.severity.in_(severity))
    if category: q = q.where(SecurityEvent.category.in_(category))
    if source: q = q.where(SecurityEvent.source.in_(source))
    with session_scope() as s:
        rows = s.execute(q).all()
    return pd.DataFrame(rows, columns=["id", "timestamp", "camera", "zone", "category", "severity",
                                       "description", "resolved", "source"])


def snapshots_df(start=None, end=None, source=None):
    q = (select(OccupancySnapshot.timestamp, Camera.name.label("camera"), Zone.name.label("zone"),
                OccupancySnapshot.count, OccupancySnapshot.source)
         .join(Camera, Camera.id == OccupancySnapshot.camera_id, isouter=True)
         .join(Zone, Zone.id == OccupancySnapshot.zone_id, isouter=True))
    if start: q = q.where(OccupancySnapshot.timestamp >= start)
    if end: q = q.where(OccupancySnapshot.timestamp < end)
    if source: q = q.where(OccupancySnapshot.source.in_(source))
    with session_scope() as s:
        rows = s.execute(q).all()
    return pd.DataFrame(rows, columns=["timestamp", "camera", "zone", "count", "source"])


def get_setting(key, default=None):
    with session_scope() as s:
        r = s.get(ApplicationSettings, key)
        return json.loads(r.value) if r else default


def set_setting(key, value):
    with session_scope() as s:
        r = s.get(ApplicationSettings, key)
        if r:
            r.value = json.dumps(value)
        else:
            s.add(ApplicationSettings(key=key, value=json.dumps(value)))


def get_settings():
    out = dict(config.DEFAULTS)
    for k in out:
        out[k] = get_setting(k, out[k])
    return out


def purge_older_than(days):
    cut = _now() - dt.timedelta(days=int(days))
    with session_scope() as s:
        ids = [i for i in s.scalars(select(SecurityEvent.id).where(SecurityEvent.timestamp < cut))]
        if ids:
            s.execute(delete(Alert).where(Alert.event_id.in_(ids)))
        s.execute(delete(SecurityEvent).where(SecurityEvent.timestamp < cut))
        s.execute(delete(OccupancySnapshot).where(OccupancySnapshot.timestamp < cut))
    return len(ids)
