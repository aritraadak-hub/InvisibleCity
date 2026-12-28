# Synthetic Demonstration Dataset (Navapur Smart District)

> **DISCLAIMER:** Every utility line, coordinate, source, inspection task, and excavation polygon in this directory is **100% fictional and synthetically generated**. It does **not** represent real underground urban infrastructure anywhere.

## Contents
- `utility_assets.geojson` — 168 synthetic utility assets across 6 categories (`water`, `sewer`, `stormwater`, `electricity`, `telecom`, `other`) with deliberate data quality defects (missing depths, missing CRS, missing provenance, stale dates, inconsistent attributes) and conflicting evidence records.
- `data_sources.json` — 7 synthetic municipal, GPR, CAD, permit, and legacy paper-map data sources.
- `excavation_polygons.geojson` — 4 sample proposed excavation footprints for PostGIS spatial screening demos.
- `inspection_tasks.json` — Metadata template for inspection queue seeding.

Regenerate deterministically from `backend/`:
```powershell
py scripts\generate_synthetic_data.py
```
