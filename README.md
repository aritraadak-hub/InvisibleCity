# InvisibleCity — Underground Urban Infrastructure Intelligence Platform

**InvisibleCity** is a full-stack geospatial intelligence platform for underground urban infrastructure, utility data quality auditing, uncertainty visualization, and record-based excavation screening.

> **IMPORTANT SAFETY NOTICE**
>
> *No conflicts found in available records does not confirm that underground utilities are absent. Professional utility locating, owner notification, permits and approved excavation procedures remain necessary.*
>
> All bundled demonstration records represent the **fictional Navapur Smart District** and are **100% synthetic**. They do **not** represent real buried infrastructure.

---

## Technology Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS v4, MapLibre GL JS, Recharts, Lucide React, React Router, TanStack Query
- **Backend:** Python, FastAPI, SQLAlchemy 2.0, GeoAlchemy2, Pydantic v2, Alembic, Shapely, GeoPandas, PyProj, ReportLab, bcrypt, PyJWT
- **Database:** Hosted **Render PostgreSQL** with **PostGIS** extension (no Docker, no local PostgreSQL required)

---

## Project Structure

```text
Invisible City/
├── backend/
│   ├── alembic/                  # Idempotent schema migrations (enables PostGIS)
│   ├── app/
│   │   ├── api/routes/           # FastAPI REST endpoints (RBAC enforced)
│   │   ├── core/                 # Config, security, exceptions
│   │   ├── database/             # Centralized Render PostgreSQL + TLS engine
│   │   ├── models/               # SQLAlchemy + GeoAlchemy2 ORM models
│   │   ├── schemas/              # Pydantic v2 schemas
│   │   ├── services/             # Quality, priority, excavation, import, reports, assistant
│   │   └── main.py
│   ├── scripts/
│   │   ├── generate_synthetic_data.py
│   │   └── seed_db.py            # Idempotent database seeder
│   ├── tests/                    # Non-destructive pytest suite
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/           # Reusable UI, Sidebar, Topbar, StatusBadges, AssistantDrawer
│   │   ├── hooks/                # Auth & Theme contexts
│   │   ├── maps/                 # Interactive MapLibre GL JS view
│   │   ├── pages/                # All 12 navigation views + Login
│   │   ├── services/             # Typed API client
│   │   └── types/
│   ├── package.json
│   └── .env.example
├── data/synthetic/               # Generated Navapur fictional GeoJSON/JSON dataset
├── docs/
│   ├── ARCHITECTURE.md
│   └── RENDER_DEPLOYMENT.md
├── render.yaml
└── .gitignore
```

---

## Windows 10 Local Setup (PowerShell)

No Docker, Bash, or local PostgreSQL installation is required.

> Note: On Windows where `python` may invoke the Microsoft Store alias, use `py` (Python Launcher) as shown below.

### 1. Create Python virtual environment & install backend dependencies

```powershell
py -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install --upgrade pip
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

### 2. Install frontend dependencies

```powershell
Set-Location frontend
npm install
Set-Location ..
```

### 3. Configure environment variables (NEVER commit `.env` files)

```powershell
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env
```

Generate a strong `SECRET_KEY`:

```powershell
.\backend\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

Open `backend\.env` and set:
- `DATABASE_URL` = your **Render PostgreSQL External Database URL** (TLS `sslmode=require` is automatically enforced for external hosts)
- `SECRET_KEY` = the generated key above
- `ENVIRONMENT=development`
- `CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173`

> Never paste database credentials into chat or commit `backend\.env`.

### 4. Run Alembic database migrations (enables PostGIS)

```powershell
Set-Location backend
.\.venv\Scripts\alembic.exe upgrade head
```

### 5. Seed the synthetic Indian-city demo dataset (idempotent)

Optionally set a custom demo login password before seeding:

```powershell
$env:DEMO_USER_PASSWORD = "ChooseAStrongDevPassword!"
.\.venv\Scripts\python.exe scripts\seed_db.py
Set-Location ..
```

Seeded demo accounts:
- `admin@invisiblecity.demo` (**Administrator**)
- `engineer@invisiblecity.demo` (**Engineer**)
- `analyst@invisiblecity.demo` (**Data Analyst**)
- `viewer@invisiblecity.demo` (**Viewer**)

### 6. Start FastAPI backend

```powershell
Set-Location backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

Verify health (credentials are never exposed):
- http://localhost:8000/api/v1/health
- http://localhost:8000/api/v1/health/db
- http://localhost:8000/docs

### 7. Start Vite frontend (in a second PowerShell window)

```powershell
Set-Location frontend
npm run dev
```

Open http://localhost:5173 in your browser.

### 8. Run automated tests

```powershell
Set-Location backend
.\.venv\Scripts\pytest.exe -v
```

To also run the opt-in live PostGIS test against an **isolated** test database:

```powershell
$env:TEST_DATABASE_URL = "postgresql://..."
.\.venv\Scripts\pytest.exe -v
```

---

## Core Capabilities

1. **Dashboard:** Live database-driven KPIs, utility distribution donut, quality audit bar chart, verification breakdown, map preview, priority summary, and activity feed.
2. **Infrastructure Map:** MapLibre GL JS with 6 color-coded utility layers, public basemap (no paid API keys), search, uncertainty styling, clickable detail drawer, fullscreen, legend, and excavation zone overlay.
3. **Utility Assets:** Full PostgreSQL/PostGIS CRUD with searchable, filterable, paginated table and RBAC protection.
4. **Data Quality Engine:** Automated validation for missing mandatory fields, duplicate IDs, invalid/empty geometries, missing/incorrect CRS, stale records, missing provenance, and inconsistent attributes.
5. **Uncertainty Intelligence:** Tracks `Verified`, `Approximate`, `Conflicting`, `Unverified`, and `Unknown` records with multi-source evidence panels.
6. **Excavation Planner:** Click-to-draw polygon screening using PostGIS `ST_Intersects`, `ST_DWithin`, and `ST_Distance` in metric CRS (`EPSG:32643`), saved history, conflict highlighting, and downloadable PDF/CSV screening reports.
7. **Inspection Priorities:** Deterministic, configurable heuristic scoring engine (0–100) clearly distinguished from physical risk predictions.
8. **Data Import Wizard:** 7-step ingestion for GeoJSON, CSV coordinates, and CSV WKT — refuses to silently assume a CRS.
9. **Reports:** PDF (ReportLab) and CSV exports for excavation screening, data quality, inventory, and inspection priority reports.
10. **RBAC, Notifications, Audit Logs & Data Assistant:** Backend-enforced permissions, immutable audit trail, read/unread alerts, and a rule-based database assistant.

---

## Deployment on Render

See [docs/RENDER_DEPLOYMENT.md](docs/RENDER_DEPLOYMENT.md) for step-by-step instructions.
