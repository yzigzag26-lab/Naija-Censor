# NaijaCensor — Nigeria Live Demographic Intelligence Engine

A full-stack implementation of the *Nigeria Live Demographic Intelligence Engine* PRD/TAD v1.0:
a transparent, weighted-ensemble population estimate for the Federal Republic of Nigeria with a
synchronized live ticker, a published uncertainty band, 36 states + FCT, and AI-verified
institutional signals from NPC, NIMC and NBS.

> **Estimates, not enumeration.** Nigeria's last census was in 2006. Every figure here is a model
> output with a dated anchor, cited inputs and a confidence margin — never presented as a count.

---

## What's inside

| Layer | Technology | Notes |
|---|---|---|
| Frontend | Next.js 14 (App Router), TypeScript, Tailwind CSS, Lucide | SSR first paint, 100 ms client ticker, no polling |
| Backend | Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2 | Typed REST API, OpenAPI docs at `/api/docs` |
| Engine | Weighted ensemble + velocity model | Pure, unit-tested functions (`backend/app/engine.py`) |
| Scheduling | APScheduler | 6-hourly news ingestion, 30-day dataset refresh |
| Storage | SQLite by default, PostgreSQL 16 in production | Supabase/Render compatible; Redis optional |
| AI | Gemini 2.5 Flash structured outputs | Deterministic heuristic extractor as fallback |

### Implemented requirements

| ID | Requirement | Where |
|---|---|---|
| FR-01 | Synchronized live ticker, ± confidence margin | `LiveTicker.tsx`, `GET /api/v1/population/live` |
| FR-02 | Births / deaths / migration today + year-to-date | `VitalStatsGrid.tsx`, engine `day_and_year_stats` |
| FR-03 | 40/30/20/10 weighted ensemble + confidence interval | `engine.compute_anchor`, `seed_data.ENSEMBLE_SNAPSHOTS` |
| FR-04 | AI news ingestion with a verification gate | `services/news.py`, Gemini schema, `POST /internal/sync` |
| FR-05 | 36 states + FCT explorer (sort, filter, export) | `StateExplorer.tsx`, `GET /api/v1/population/states` |
| FR-06 | Methodology & source transparency | `/methodology`, `GET /api/v1/methodology` |
| NFR | SSR, semantic HTML, tabular numerals, <50 ms API | force-dynamic SSR, `font-variant-numeric`, SQLite/Redis cache |

---

## Quick start

Requirements: Python 3.11+, Node 20+.

```bash
# 1 — backend (terminal A)
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
PYTHONPATH=. .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000

# 2 — frontend (terminal B)
cd frontend
npm install
BACKEND_URL=http://127.0.0.1:8000 npx next dev -H 0.0.0.0 -p 3000
```

Open http://localhost:3000. The database seeds itself on first boot (37 states, ensemble anchor,
bundled news fixtures) — there is no migration step and no external service required.

Or use the shortcuts:

```bash
make setup      # install everything
make backend    # FastAPI on :8000
make frontend   # Next.js on :3000
make test       # 28 backend tests + hydration check
make build      # production frontend build
```

The API docs are proxied at `/api-docs`; raw JSON is available under `/engine/*`.

---

## The model

```
P_anchor = 0.40·P_grid3 + 0.30·P_un_medium + 0.20·P_admin + 0.10·P_migration
V_net    = (Annual_Births − Annual_Deaths + Annual_Net_Migration) / 31,536,000
P_live(t)= P_anchor + (t_now_utc − T_anchor_utc) × V_net
```

Bundled reference snapshots (replaceable by live sync):

| Member | Weight | Value | As of | Source |
|---|---:|---:|---|---|
| GRID3 / WorldPop bottom-up | 40% | 231,800,000 | 2024-11 | satellite rooftop counts |
| UN WPP 2024 medium variant | 30% | 237,527,000 | 2025-07 | UN Data Portal, location 566 |
| NPC / NIMC / NBS administrative floor | 20% | 226,400,000 | 2025-09 | NIN + birth-registry coverage |
| IOM DTM migration adjustment | 10% | 234,600,000 | 2025-06 | displacement & border flows |

→ anchor **232,718,100**, weighted SD ≈ 3.9 M, published margin **±1.70%** (floored at 1.2%,
capped at 3.0%), net velocity **≈ 0.188 people/second**.

State rows are projected from the 2006 census with state-specific growth, then scaled pro-rata so
all 37 rows sum *exactly* to the national anchor. Population density uses official land areas.

### Guardrails

- AI-extracted news **never** mutates the ticker automatically.
- Automated syncs may not move the anchor more than **5%** without approval; every change is
  written to `calibration_audit` with actor + reason.
- Verified signals require credibility ≥ 0.55 **and** a high-trust domain (.gov.ng, UN, World Bank,
  IOM, DHS) — or an explicit admin approval.
- A failed UN/World Bank/HDX fetch logs a `fallback` audit row and keeps the bundled snapshot; the
  ticker never breaks because a third party is down.

---

## API

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/population/live` | server UTC, anchor, current population, velocity, flows, CI, milestone |
| GET | `/api/v1/population/states` | 37 rows · `?zone=South West&sort=-density_per_km2` |
| GET | `/api/v1/population/states/{code}` | single state profile (`LA`, `KN`, …) |
| GET | `/api/v1/population/zones` | six geopolitical rollups |
| GET | `/api/v1/news/verified` | paginated verified signals · `?category=` `?agency=` |
| GET | `/api/v1/news/signals` | all signals incl. unverified, for transparency |
| POST | `/api/v1/news/{id}/approve` | admin approval gate |
| GET | `/api/v1/methodology` | weights, formulas, sources, guardrails as JSON |
| GET | `/api/v1/sources/status` | last ETL attempt per source |
| POST | `/api/v1/internal/sync` | protected sync: UN/World Bank/HDX + Gemini extraction |
| POST | `/api/v1/internal/recalibrate` | force recalibration from the current ensemble |
| GET | `/api/v1/internal/calibration-history` | immutable calibration audit trail |
| GET | `/api/v1/health` | liveness + effective configuration |

Example:

```bash
curl -s http://localhost:8000/api/v1/population/live | jq
```

```json
{
  "server_utc": "2026-12-10T14:04:06Z",
  "anchor_population": 232718100,
  "current_population": 232718575,
  "confidence_margin": 0.017,
  "net_per_second": 0.1877,
  "confidence_band": { "low": 228762800, "high": 236673900 },
  "today": { "births": 13843, "deaths": 4280, "net_migration": -56, "net_growth": 9507 },
  "data_mode": "bundled"
}
```

If `REQUIRE_ADMIN_TOKEN=true`, protected routes require `X-Admin-Token: $ADMIN_TOKEN`.

---

## AI ingestion pipeline

1. Fetch three Google News RSS queries (NPC/census, birth registration/NIN, IDP/IOM).
2. Clean the article text and send it to Gemini with a strict response schema
   (`is_relevant…`, `agency_or_source`, `metric_category`, `extracted_numeric_value`,
   `summary_one_sentence`, `credibility_score`).
3. If Gemini is unavailable, a deterministic extractor (agency + category regexes, unit-aware
   number parsing, domain trust tiers) produces the same schema — rows are labelled with the engine
   that produced them.
4. Apply the verification gate, dedupe by URL, persist, and audit the run.

Portals without stable RSS (NPC/NBS/NIMC) are handled by the `sources.py` fetchers, which can be
extended with BeautifulSoup selectors; failures degrade to cached snapshots by design.

---

## Testing

```bash
cd backend  && .venv/bin/python -m pytest -q    # 28 passed
cd frontend && npx tsc --noEmit                 # strict type check
cd frontend && npm run test:hydration           # SSR vs client render parity
cd frontend && npm run build                    # production build
```

Coverage includes ensemble weighting and CI clamping, velocity/flow maths, exact state allocation,
zone rollups, sort/filter behaviour, the verification gate, admin auth, graceful sync failure, and
**ISO-8601 millisecond serialization** (a microsecond timestamp makes Safari produce `Invalid Date`,
which surfaced as React's "Text content does not match server-rendered HTML").

The hydration check renders the four client components with `react-dom/server`, hydrates them in
jsdom with the same payload, and fails on any text mismatch — it reproduces the original bug when a
microsecond timestamp is reintroduced.

### Hydration safety

- API timestamps are serialized with exactly **3 fractional digits** (`…T14:22:10.507Z`).
- `LiveTicker` and `VitalStatsGrid` render the server's own numbers for the hydration pass and only
  start their UTC clocks after mount.
- Number formatting avoids `Intl.NumberFormat` (ICU differences between Node and browsers).
- `<html translate="no" suppressHydrationWarning>` neutralises machine translation and
  extension-injected text nodes.

---

## Configuration

Backend (`backend/.env`, see `.env.example`):

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | SQLite file | Postgres DSN for production (Supabase, Render, Neon) |
| `REDIS_URL` | unset | Enables Redis cache; otherwise in-process TTL |
| `GEMINI_API_KEY` | unset | Enables Gemini extraction; otherwise heuristic |
| `ADMIN_TOKEN` / `REQUIRE_ADMIN_TOKEN` | `dev-admin-token` / `false` | Protect internal routes |
| `ENABLE_BACKGROUND_JOBS` | `true` | APScheduler ingestion jobs |
| `MAX_AUTO_ANCHOR_DRIFT` | `0.05` | Guardrail for automated recalibration |
| `ALLOWED_ORIGINS` | localhost:3000 | CORS allowlist |

Frontend (`frontend/.env.local`):

| Variable | Purpose |
|---|---|
| `BACKEND_URL` | Server-side FastAPI origin (never sent to the browser) |
| `ADMIN_TOKEN` | Forwarded by `/api/control/sync` only |
| `NEXT_PUBLIC_SITE_URL` | Canonical origin for sitemap/robots |

---

## Project structure

```
.
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app, CORS, lifespan
│   │   ├── engine.py          # pure ensemble + ticker maths
│   │   ├── models.py          # SQLAlchemy schema (TAD §2.5)
│   │   ├── schemas.py         # Pydantic response contracts
│   │   ├── seed_data.py       # dated snapshots, 37 state rows, fixtures
│   │   ├── seed.py            # idempotent bootstrap
│   │   ├── scheduler.py       # APScheduler jobs
│   │   ├── routers/           # population, news, internal
│   │   └── services/          # model state, sources, AI news pipeline
│   ├── scripts/import_grid3.py
│   ├── tests/                 # 28 tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── app/               # layout, page, methodology, error/loading, robots, sitemap
│       ├── components/        # ticker, vitals, state explorer, signals, dial, sources
│       ├── scripts/           # hydration regression check
│       └── lib/               # typed API client + formatters
├── docs/DEPLOYMENT.md
├── render.yaml
└── Makefile
```

---

## Deployment

- **Frontend → Vercel**: root directory `frontend`, set `BACKEND_URL` to the public API and
  `ADMIN_TOKEN` to the same secret as the backend.
- **Backend → Render / Cloud Run**: `backend/Dockerfile` is production-ready; `render.yaml` wires a
  Postgres instance, generated admin token and health check.
- **Database → Supabase**: paste the pooled Postgres DSN into `DATABASE_URL`; tables are created on
  boot and the seed is idempotent.

Details and a checklist: [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

The source specification is archived at [`docs/PRD-v1.0.pdf`](docs/PRD-v1.0.pdf).

---

## Known limitations

- Bundled snapshots are dated reference values, not a live pull. Run `POST /api/v1/internal/sync`
  with outbound network access (or mount the app where the UN/World Bank APIs are reachable) to
  refresh them.
- The sandbox/CI environment used to build this has no internet egress beyond package registries;
  ingestion therefore exercises its fallback path and the UI labels it "bundled snapshots".
- NPC/NBS/NIMC HTML scrapers need selectors updated when those portals change; the RSS + API paths
  are the stable ones.
- A real census release should replace the ensemble outright — the admin calibration +
  `calibration_audit` trail exists for exactly that moment.

## License

Code MIT. Methodology and published figures CC BY 4.0 — cite “NaijaCensor, weighted ensemble
estimate, anchor timestamp + margin”.
