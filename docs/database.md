# Database
Tables: `cameras`, `zones`, `security_events`, `occupancy_snapshots`, `alerts`, `application_settings`.
Events and snapshots carry `source` = `detection` or `synthetic` so demo data is never confused with real output.
**Schema updates:** `init_db()` creates missing tables only. For column changes, bump `SCHEMA_VERSION` in `src/db.py` and migrate with Alembic (or recreate the SQLite file). PostgreSQL: set `NAINA_DB_URL` and `pip install psycopg2-binary`.
