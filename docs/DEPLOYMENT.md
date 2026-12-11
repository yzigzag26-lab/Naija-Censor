# Deployment

The stack is two deployables plus a database. Nothing else is required.

Two supported shapes. **All-Vercel** needs no other vendor; **Vercel + Render** adds a
persistent process and Postgres for scheduled ingestion.

```
All-Vercel
  Vercel · naijacensor       (Next.js, SSR + /engine proxy)
      └─server-side fetch─▶  Vercel · naijacensor-api  (FastAPI as one Python function)
                                   └─▶ SQLite in /tmp (ephemeral, reseeded on cold start)

Vercel + Render
  Vercel (Next.js)  ──server-side fetch──▶  Render / Cloud Run (FastAPI)  ──▶  Postgres (Supabase)
                                                    └──▶ Redis (optional)  ·  Gemini API (optional)
```

## 0 · Live production instance (all-Vercel)

Both deployables are already running on Vercel (team **Kalinux**), auto-deployed from `main`:

| Service | Project | URL | Health |
|---|---|---|---|
| Frontend | `naijacensor` (root `frontend`, Next.js) | <https://naijacensor.vercel.app> | `/` and `/methodology` render the anchor server-side |
| API | `naijacensor-api` (root `backend`, FastAPI) | <https://naijacensor-api.vercel.app> | `/api/v1/health` → `status: ok` |

Environment: on the API, `ENVIRONMENT=production`, `REQUIRE_ADMIN_TOKEN=true` and an encrypted
`ADMIN_TOKEN`; on the frontend, `BACKEND_URL=https://naijacensor-api.vercel.app` (baked in at build
time — change it and redeploy) plus the same `ADMIN_TOKEN`. The browser only talks to the frontend
origin: `/engine/*` is rewritten server-side to the API's `/api/v1/*` (e.g.
`https://naijacensor.vercel.app/engine/population/live`).

Both functions run in region `iad1`. On the live instance the numbers come from the **bundled dated
dataset**, which is exactly what the platform is designed to fall back to; `/api/v1/internal/sync`
still runs but its writes live in that instance's `/tmp` SQLite and disappear with the instance
(see §1b). For durable scheduled ingestion, promote the Render/Postgres shape in §2.

## 1 · Database — Supabase

1. Create a Supabase project and copy the **pooled** connection string
   (`postgresql://postgres.<ref>:<password>@<region>.pooler.supabase.com:6543/postgres`).
2. Convert it to a SQLAlchemy DSN by prefixing the driver:

   ```
   DATABASE_URL=postgresql+psycopg://postgres.<ref>:<password>@<region>.pooler.supabase.com:6543/postgres
   ```

3. Tables are created on startup (`Base.metadata.create_all`) and seeding is idempotent, so the
   first request provisions the schema. For controlled migrations, add Alembic later — the schema
   already matches TAD §2.5.

## 1b · Backend on Vercel (serverless, no extra vendor)

The API ships a Vercel entry point at `backend/api/index.py`. Vercel's FastAPI
preset serves `app` from that file and routes **every path to it unchanged** —
which is why `backend/vercel.json` deliberately contains **no rewrites**. Since
2026 Vercel routes internal rewrites by the destination path, so a catch-all
rule would deliver `/api/index` to FastAPI and 404 the whole API
(`tests/test_vercel_entry.py` guards this).

1. Create a project with **Root Directory** `backend` (framework preset: FastAPI).
2. Environment variables:
   - `ADMIN_TOKEN` — same value as the frontend (server-side only)
   - `REQUIRE_ADMIN_TOKEN` — `true`
   - `ENVIRONMENT` — `production`
   - `GEMINI_API_KEY` — optional
3. Deploy, then verify `https://<api>.vercel.app/api/v1/health` and
   `/api/v1/population/live`.

What changes automatically on Vercel (`VERCEL=1` is set by the platform):

| Setting | On Vercel | Why |
|---|---|---|
| `DATABASE_URL` | `sqlite:////tmp/naija_censor.db` | the bundle filesystem is read-only |
| `ENABLE_BACKGROUND_JOBS` | `false` | a scheduler cannot outlive a request |

The database is a cache of the dated calibration dataset plus news fixtures, so
a cold start reseeds it in well under a second and nothing is lost. Two
consequences to know about: writes (news sync, calibration) are per-instance and
ephemeral, and `/api/v1/internal/sync` works but its results do not persist. For
durable ingestion use the Render/Cloud Run shape below with Postgres.

`backend/.vercelignore` keeps tests and the virtualenv out of the function
bundle; `maxDuration` is 30 s in `backend/vercel.json`.

## 2 · Backend — Render (blueprint included)

`render.yaml` at the repo root defines the web service, a starter Postgres, a generated
`ADMIN_TOKEN`, health checks and auto-deploy.

1. In Render: **New → Blueprint**, select this repository.
2. Set `GEMINI_API_KEY` (optional) and `ALLOWED_ORIGINS` to your Vercel domain.
3. Deploy. Verify `https://<service>.onrender.com/api/v1/health`.

### Cloud Run alternative

```bash
cd backend
gcloud builds submit --tag gcr.io/PROJECT/naijacensor-api
gcloud run deploy naijacensor-api \
  --image gcr.io/PROJECT/naijacensor-api \
  --set-env-vars DATABASE_URL="postgresql+psycopg://...",REQUIRE_ADMIN_TOKEN=true,ADMIN_TOKEN="$(openssl rand -hex 24)" \
  --allow-unauthenticated --port 8000
```

The Docker image listens on `$PORT`, exposes `/api/v1/health`, and installs `psycopg` + `redis`.

## 3 · Frontend — Vercel

1. Import the repo, set **Root Directory** to `frontend` (framework preset: Next.js).
2. Environment variables:
   - `BACKEND_URL` = `https://<api-host>` — the Render URL, or the `naijacensor-api`
     Vercel URL from §1b (server-side only; baked in at build time)
   - `ADMIN_TOKEN` = same value as the backend
   - `NEXT_PUBLIC_SITE_URL` = `https://<your-domain>`
3. Deploy. `/api/control/sync` proxies the protected sync call server-side, so the admin token is
   never shipped to the browser.

## 4 · Scheduled ingestion

`render.yaml` keeps `ENABLE_BACKGROUND_JOBS=true`, so APScheduler runs inside the web process
(6-hourly news, 30-day datasets). For stricter separation:

- Disable in-process jobs (`ENABLE_BACKGROUND_JOBS=false`).
- Create a Render Cron Job on the same image:
  `curl -X POST -H "X-Admin-Token: $ADMIN_TOKEN" https://<api>/api/v1/internal/sync`
- Run two replicas and move the cache to Redis so all instances share the active parameters.

## 5 · Production checklist

- [ ] `REQUIRE_ADMIN_TOKEN=true` with a 32+ byte random token, set on both services.
- [ ] `ALLOWED_ORIGINS` limited to the exact frontend origin(s).
- [ ] Postgres backups enabled; `calibration_audit` retained.
- [ ] `GEMINI_API_KEY` set and the first sync verified (`/api/v1/sources/status` shows `ok`).
- [ ] Confirm `/api/v1/population/states` sums to the anchor after seeding.
- [ ] Confirm the ticker shows the same integer in two timezones (UTC anchor check).
- [ ] Uptime check on `/api/v1/health` and on the Vercel root.
- [ ] Replace bundled snapshots with a fresh `POST /api/v1/internal/sync` and re-check the
      confidence margin.
