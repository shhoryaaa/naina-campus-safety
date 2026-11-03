import datetime as dt
import json
import pandas as pd
import plotly.express as px
import streamlit as st
from src import analytics, config, db, pipeline
from dashboard.theme import card, empty


def _sources():
    st.sidebar.markdown("---")
    syn = st.sidebar.toggle("Include synthetic demo data", value=True,
                            help="Synthetic rows are generated demo data, not real detections.")
    return None if syn else ["detection"]


def overview(src):
    ev, sn = db.events_df(source=src), db.snapshots_df(source=src)
    today = ev[pd.to_datetime(ev["timestamp"]).dt.date == dt.date.today()] if len(ev) else ev
    live = sn[sn["zone"].isna()].sort_values("timestamp")
    c = st.columns(5)
    card(c[0], "Cameras", len(db.list_cameras()))
    card(c[1], "Active sessions", sum(x["status"] == "running" for x in db.list_cameras()))
    card(c[2], "People (latest)", int(live["count"].iloc[-1]) if len(live) else 0, "anonymous count")
    card(c[3], "Events today", len(today))
    card(c[4], "Open high/critical", int(((ev["severity"].isin(["high", "critical"])) & ~ev["resolved"]).sum()) if len(ev) else 0)
    st.write("")
    if ev.empty:
        return empty("No data yet", "Run **Live Monitoring** or generate demo data (`python scripts/generate_demo_data.py`).")
    a, b = st.columns(2)
    a.plotly_chart(px.bar(analytics.hourly_events(ev), x="hour", y="events", title="Event frequency by hour"), use_container_width=True)
    b.plotly_chart(px.area(analytics.occupancy_trend(sn, "1h"), x="timestamp", y="people", title="Occupancy trend"), use_container_width=True)
    a, b = st.columns([1, 2])
    a.plotly_chart(px.pie(analytics.category_counts(ev), names="category", values="events", hole=.55, title="Event distribution"), use_container_width=True)
    b.markdown("##### Recent activity")
    b.dataframe(ev.head(10)[["timestamp", "camera", "zone", "category", "severity", "source"]], hide_index=True, use_container_width=True)


def live(_):
    st.subheader("Live monitoring")
    s = db.get_settings()
    kind = st.radio("Source", ["Demo video", "Upload video", "Webcam / stream URL"], horizontal=True)
    path = None
    if kind == "Demo video":
        path = str(config.DEMO_VIDEO) if config.DEMO_VIDEO.exists() else None
        if path is None: st.warning("Demo video missing. Run `python scripts/download_demo.py` or upload a video.")
    elif kind == "Upload video":
        f = st.file_uploader("Video file", type=["mp4", "avi", "mov", "mkv"])
        if f:
            config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
            p = config.UPLOAD_DIR / f.name
            p.write_bytes(f.getbuffer()); path = str(p)
    else:
        v = st.text_input("Webcam index or RTSP/HTTP URL", "0")
        path = int(v) if v.isdigit() else v
        st.caption("Server-side webcams only exist where the app runs (not on Colab / Streamlit Cloud).")
    c1, c2, c3 = st.columns([2, 2, 1])
    name = c1.text_input("Camera name", "Camera 1")
    conf = c2.slider("Confidence threshold", .1, .9, float(s["conf"]))
    start = c3.button("▶ Start", type="primary", use_container_width=True)
    st.button("■ Stop", help="Stops the session and discards all temporary tracking IDs.")
    img_ph, stat_ph = st.empty(), st.empty()
    if start and path is not None:
        cam = db.get_or_create_camera(name, str(path))
        db.set_camera_status(cam["id"], "running")
        try:
            with st.spinner("Loading model…"):
                pass
            for img, st_ in pipeline.run(path, cam["id"], conf, s):
                img_ph.image(img, channels="RGB", use_container_width=True)
                stat_ph.markdown(f"**FPS** {st_['fps']:.1f} · **People** {st_['people']} · "
                                 f"**Zone counts** {st_['counts']} · **Status** 🟢 running")
            st.success("Session ended. Temporary tracking IDs were cleared.")
        except pipeline.SourceError as e:
            st.error(f"Camera/video problem: {e}")
        except Exception as e:
            st.error(f"Processing error: {e}")
        finally:
            db.set_camera_status(cam["id"], "idle")
    elif not start:
        empty("Pick a source and press Start", "People are detected and tracked anonymously; IDs are temporary.")


def zones(_):
    st.subheader("Zone management")
    st.caption("Polygon points are normalised (0–1) so zones scale to any resolution.")
    zs = db.list_zones()
    if zs:
        st.dataframe(pd.DataFrame(zs).drop(columns=["created_at"]), hide_index=True, use_container_width=True)
    pick = st.selectbox("Edit zone", ["➕ New zone"] + [f"{z['id']} · {z['name']}" for z in zs])
    z = next((x for x in zs if pick.startswith(str(x["id"]) + " ")), None) or {
        "name": "", "polygon": [[.1, .1], [.4, .1], [.4, .4], [.1, .4]], "severity": "medium",
        "max_occupancy": 5, "restricted": True, "op_start": "08:00", "op_end": "18:00", "enabled": True}
    with st.form("zone"):
        name = st.text_input("Name", z["name"])
        poly = st.text_area("Polygon JSON", json.dumps(z["polygon"]))
        a, b, c = st.columns(3)
        sev = a.selectbox("Severity", config.SEVERITIES, config.SEVERITIES.index(z["severity"]))
        lim = b.number_input("Max occupancy", 1, 500, int(z["max_occupancy"] or 5))
        restr = c.checkbox("Restricted", z["restricted"])
        h1, h2, en = st.columns(3)
        s1, s2 = h1.text_input("Operating from (HH:MM)", z["op_start"] or ""), h2.text_input("Operating to", z["op_end"] or "")
        en = en.checkbox("Enabled", z["enabled"])
        ok = st.form_submit_button("Save zone", type="primary")
    if ok:
        try:
            pts = json.loads(poly)
            assert len(pts) >= 3 and all(0 <= x <= 1 and 0 <= y <= 1 for x, y in pts), "need ≥3 points within 0–1"
            db.save_zone(dict(id=z.get("id"), name=name, polygon=pts, severity=sev, max_occupancy=int(lim),
                              restricted=restr, op_start=s1 or None, op_end=s2 or None, enabled=en))
            st.success("Saved"); st.rerun()
        except Exception as e:
            st.error(f"Invalid zone: {e}")
    if z.get("id") and st.button("🗑 Delete zone"):
        db.delete_zone(z["id"]); st.rerun()


def events(src):
    st.subheader("Security events")
    all_ev = db.events_df(source=src)
    if all_ev.empty:
        return empty("No events recorded", "Events appear when zones, occupancy limits or operating hours are triggered.")
    c = st.columns(5)
    d = c[0].date_input("Date range", [])
    cat = c[1].multiselect("Type", sorted(all_ev["category"].unique()))
    cam = c[2].multiselect("Camera", sorted(all_ev["camera"].dropna().unique()))
    zn = c[3].multiselect("Zone", sorted(all_ev["zone"].dropna().unique()))
    sev = c[4].multiselect("Severity", config.SEVERITIES)
    start = dt.datetime.combine(d[0], dt.time.min) if len(d) > 0 else None
    end = dt.datetime.combine(d[-1], dt.time.max) if len(d) > 1 else None
    ev = db.events_df(start, end, cam or None, zn or None, sev or None, cat or None, src)
    st.dataframe(ev, hide_index=True, use_container_width=True)
    rid = st.number_input("Resolve event ID", 0, step=1)
    if st.button("Mark resolved") and rid:
        db.resolve_event(int(rid)); st.rerun()


def analytics_page(src):
    st.subheader("Analytics")
    ev, sn = db.events_df(source=src), db.snapshots_df(source=src)
    if ev.empty:
        return empty("Nothing to analyse yet")
    a, b = st.columns(2)
    a.plotly_chart(px.bar(analytics.hourly_events(ev), x="hour", y="events", title="Hourly event frequency"), use_container_width=True)
    b.plotly_chart(px.line(analytics.daily_events(ev), x="date", y="events", markers=True, title="Daily event frequency"), use_container_width=True)
    a, b = st.columns(2)
    a.plotly_chart(px.line(analytics.occupancy_trend(sn), x="timestamp", y="people", title="Crowd occupancy trend"), use_container_width=True)
    b.plotly_chart(px.bar(analytics.zone_occupancy(sn), x="zone", y=["mean", "max"], barmode="group", title="Zone-wise occupancy"), use_container_width=True)
    a, b = st.columns(2)
    a.plotly_chart(px.pie(analytics.category_counts(ev), names="category", values="events", title="Event categories"), use_container_width=True)
    b.markdown("##### Peak occupancy"); b.dataframe(analytics.peak_occupancy(sn), hide_index=True, use_container_width=True)


def reports(src):
    st.subheader("Reports")
    d = st.date_input("Date range", [dt.date.today() - dt.timedelta(days=7), dt.date.today()])
    start = dt.datetime.combine(d[0], dt.time.min)
    end = dt.datetime.combine(d[-1], dt.time.max)
    ev, sn = db.events_df(start, end, source=src), db.snapshots_df(start, end, source=src)
    sm = analytics.summary(ev, sn)
    c = st.columns(4)
    for col, (k, v) in zip(c, sm.items()): card(col, k.replace("_", " "), v)
    st.write("")
    if ev.empty: return empty("No events in this range")
    st.download_button("⬇ Events CSV", analytics.events_csv(ev), "naina_events.csv", "text/csv")
    st.download_button("⬇ Occupancy CSV", sn.to_csv(index=False).encode(), "naina_occupancy.csv", "text/csv")
    st.dataframe(analytics.category_counts(ev), hide_index=True)


def settings(_):
    st.subheader("Settings")
    s = db.get_settings()
    with st.form("s"):
        a, b, c = st.columns(3)
        conf = a.slider("Detection threshold", .05, .95, float(s["conf"]))
        buf = b.number_input("Track buffer (frames)", 1, 300, int(s["track_buffer"]))
        skip = c.number_input("Process every Nth frame", 1, 30, int(s["frame_skip"]))
        a, b, c = st.columns(3)
        cd = a.number_input("Alert cooldown (s)", 1, 3600, int(s["cooldown"]))
        dw = b.number_input("Occupancy dwell (s)", 1, 3600, int(s["dwell"]))
        cr = c.number_input("Crowd threshold (people)", 1, 1000, int(s["crowd_threshold"]))
        a, b, c = st.columns(3)
        o1, o2 = a.text_input("Operating from", s["op_start"]), b.text_input("Operating to", s["op_end"])
        ret = c.number_input("Retention (days)", 1, 3650, int(s["retention_days"]))
        st.checkbox("Store raw video", False, disabled=True, help="Disabled by design.")
        ok = st.form_submit_button("Save", type="primary")
    if ok:
        try:
            new = config.validate(dict(conf=conf, track_buffer=buf, frame_skip=skip, cooldown=cd, dwell=dw,
                                       crowd_threshold=cr, op_start=o1, op_end=o2, retention_days=ret))
            for k, v in new.items(): db.set_setting(k, v)
            st.success("Settings saved")
        except Exception as e:
            st.error(str(e))
    if st.button("Purge data older than retention"):
        st.success(f"Removed {db.purge_older_than(s['retention_days'])} old events")
    st.markdown("##### Privacy"); st.info("No faces, biometrics, names or cross-camera matching. Tracking IDs are temporary and "
                                           "discarded when a session ends. Raw video is not stored. See docs/privacy.md.")
    st.caption(f"Database: `{config.DB_URL}` · engine {db.get_engine().dialect.name}")
