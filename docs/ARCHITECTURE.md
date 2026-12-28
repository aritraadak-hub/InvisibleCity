# InvisibleCity Architecture

## Spatial Reference Strategy
- **Storage CRS:** `EPSG:4326` (WGS 84 lon/lat) across all PostGIS geometry columns (`utility_assets.geometry`, `excavation_assessments.polygon_geom`) with `GiST` spatial indexes.
- **Metric Computation CRS:** `EPSG:32643` (WGS 84 / UTM Zone 43N) used dynamically via `ST_Transform` (PostGIS) and `pyproj.Transformer` (Python/Shapely) for accurate lengths (m), polygon areas (m²), buffer screening (`ST_DWithin`), and shortest distances (`ST_Distance`).
- **Import Policy:** Explicit CRS declaration is strictly enforced during GeoJSON/CSV ingestion; ambiguous data without CRS is rejected rather than silently assumed.

## Database Security & Connection Handling
- Centralized module: `backend/app/database/session.py`
- Reads `DATABASE_URL` solely from environment variables.
- Rejects missing URLs or SQLite fallbacks explicitly (`DatabaseConfigurationError`).
- Normalizes `postgres://` and `postgresql://` to SQLAlchemy + `psycopg` (v3).
- Automatically enforces `sslmode=require` for external hosts (e.g., local Windows dev connecting to Render PostgreSQL).
- Redacts passwords and usernames in all diagnostic helpers; `/api/v1/health/db` reports only non-sensitive metadata (`status`, `connection_mode`, `tls_required`, `postgres_version`, `postgis_version`).

## Key Database Tables
`roles`, `users`, `utility_types`, `data_sources`, `utility_assets`, `asset_evidence`, `data_quality_issues`, `excavation_assessments`, `assessment_conflicts`, `inspection_tasks`, `scoring_configs`, `reports`, `notifications`, `audit_events`, `import_jobs`.

## Safety & Epistemic Boundaries
- Heuristic inspection priority scores are decision-support indices — **never** validated physical risk predictions.
- Excavation assessments screen **available records only** and always carry the mandatory safety warning.
- Synthetic demo data (`Navapur Smart District`) is flagged via `is_synthetic=True` and clearly labeled across the UI and exports.
