# Deployment

The stack is two deployables plus a database. Nothing else is required.

```
Vercel (Next.js)  ──server-side fetch──▶  Render / Cloud Run (FastAPI)  ──▶  Postgres (Supabase)
                                                    │
                                                    └──▶ Redis (optional)  ·  Gemini API (optional)
```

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

1. Import the repo, set **Root Directory** to `frontend`.
2. Environment variables:
   - `BACKEND_URL` = `https://<api-host>` (server-side only)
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
