# Render Deployment Guide (No Docker Required)

Deploy InvisibleCity using your **existing Render PostgreSQL database**, one **Render Web Service** (FastAPI backend), and one **Render Static Site** (React/Vite frontend).

> **Important:** Place the backend Web Service and PostgreSQL database in the **same Render region** so the backend can use the low-latency **Internal Database URL**. Avoid creating paid resources unless you explicitly approve them.

---

## 1. Database (Existing Render PostgreSQL)
1. In the Render Dashboard, open your PostgreSQL instance.
2. Confirm its **Region** (e.g., Singapore / Oregon / Frankfurt).
3. Copy:
   - **External Database URL** → use locally in `backend/.env` on Windows.
   - **Internal Database URL** → use in the Render backend Web Service environment variables.
4. Migrations automatically execute `CREATE EXTENSION IF NOT EXISTS postgis;` idempotently.

---

## 2. Backend Web Service (`invisiblecity-api`)
Create a new **Web Service** connected to your GitHub repo:
- **Runtime:** Python 3
- **Region:** Same region as your Render PostgreSQL database
- **Root Directory:** `backend`
- **Build Command:** `pip install -r requirements.txt`
- **Pre-Deploy Command:** `alembic upgrade head`
- **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Health Check Path:** `/api/v1/health`

### Environment Variables
| Key | Value |
|---|---|
| `DATABASE_URL` | Render PostgreSQL **Internal Database URL** |
| `SECRET_KEY` | Strong random secret (use Render Generate Value) |
| `ENVIRONMENT` | `production` |
| `CORS_ORIGINS` | `https://<your-frontend-service>.onrender.com` |
| `DEMO_USER_PASSWORD` | *(Optional, only if running `seed_db.py` in production)* |

### Initial Migration & Seed (from Render Shell)
```bash
alembic upgrade head
python scripts/seed_db.py
```

---

## 3. Frontend Static Site (`invisiblecity-web`)
Create a new **Static Site** connected to the same GitHub repo:
- **Root Directory:** `frontend`
- **Build Command:** `npm install && npm run build`
- **Publish Directory:** `dist`

### Rewrite Rule (for React Router SPA)
- **Source:** `/*`
- **Destination:** `/index.html`
- **Action:** `Rewrite`

### Environment Variables (Public Only!)
| Key | Value |
|---|---|
| `VITE_API_BASE_URL` | `https://<your-backend-service>.onrender.com` |

> **Security check:** Never add `DATABASE_URL` or `SECRET_KEY` to frontend environment variables.
