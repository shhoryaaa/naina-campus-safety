<p align="center"><img src="assets/logo/naina_logo.svg" width="340" alt="NAINA"></p>

# NAINA — Intelligent Campus Safety Platform
**See More. Secure Better.**

NAINA turns CCTV-style video into anonymous safety analytics: person detection (YOLO), temporary per-session tracking (ByteTrack), restricted-zone events, crowd-density alerts, after-hours monitoring and a dark security-operations dashboard (Streamlit + Plotly).

> **Privacy first:** no face recognition, no biometrics, no names, no ReID, no cross-camera matching, no stored raw video. See [docs/privacy.md](docs/privacy.md).

## Features
- YOLO person-only detection with confidence threshold, FPS display, graceful errors for missing/corrupt video or unavailable cameras
- ByteTrack IDs (temporary, drawn with trails, expired after a configurable buffer, wiped at session end)
- Polygon zones: entry, exit, continuous occupancy, occupancy limits, per-zone operating hours, severity, duplicate-alert cooldown
- Dashboard: Overview, Live Monitoring, Zones, Events (filters), Analytics (Plotly), Reports (CSV), Settings
- SQLAlchemy (SQLite default, PostgreSQL optional); synthetic demo data is always tagged `synthetic` and can be hidden with one toggle

## Architecture
```mermaid
flowchart LR
  V[Video / webcam] --> D[YOLO person detector]
  D --> T[ByteTrack temporary IDs]
  T --> Z[Zone & crowd monitor]
  Z --> E[(SQLite / PostgreSQL)]
  E --> A[Analytics]
  A --> U[Streamlit dashboard]
  T --> O[Annotated live frames] --> U
```

## Quick start
**Google Colab:** open `NAINA_Colab.ipynb` and run all cells.
**Windows:** double-click `setup_windows.bat` (creates venv, installs, downloads weights/video, seeds DB, starts app).
**Docker:** `docker compose up --build` → http://localhost:8501
**Manual:**
```bash
pip install -r requirements.txt
python scripts/download_demo.py && python scripts/generate_demo_data.py
streamlit run app.py
python -m pytest -q
```

## Repository layout
`src/` (zones, detector, pipeline, db, analytics, demo) · `dashboard/` (theme, pages) · `scripts/` · `tests/` · `docs/`

## Database
`cameras`, `zones`, `security_events`, `occupancy_snapshots`, `alerts`, `application_settings` — details in [docs/database.md](docs/database.md).

## Methodology
Frames are sampled (`frame_skip`), detected with YOLOv8n (class 0 only), tracked via Ultralytics' ByteTrack, and each person's foot point (bottom-centre of the box) is tested against normalised zone polygons. Events are de-duplicated by a per-zone/category cooldown. Occupancy snapshots are stored every 5 s.

## Demo data & licence
Demo video: Intel IoT DevKit sample videos (check the repository's licence/attribution terms before redistributing): https://github.com/intel-iot-devkit/sample-videos. Synthetic events (`[SYNTHETIC]`) are generated for dashboard demonstration only and are **not** detections or performance measurements.

## Screenshots
Generated from the real running app by `scripts/take_screenshots.py` (the Colab notebook does this):
`assets/screenshots/overview.png`, `live.png`, `events.png`, `analytics.png`, `zones.png`, `reports.png`, `settings.png`

## Limitations
- Accuracy depends on camera angle, resolution and lighting; no accuracy benchmark is claimed.
- Server-side webcam capture does not work on Colab / Streamlit Cloud; processing stops when the session ends.
- After-hours rules use the machine's wall-clock time, even for uploaded recordings.
- Zone polygons are edited as JSON (no drawing canvas yet). No login screen yet.

## Future work
Polygon drawing canvas, authentication/roles, Alembic migrations, RTSP reconnect logic, heatmaps.

## References
Ultralytics YOLO · ByteTrack (Zhang et al., ECCV 2022) · Streamlit · Plotly · SQLAlchemy
