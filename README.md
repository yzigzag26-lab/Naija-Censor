# NaijaCensor — Nigeria Live Demographic Intelligence Engine

A full-stack implementation of the *Nigeria Live Demographic Intelligence Engine* PRD/TAD v1.0:
a transparent, weighted-ensemble population estimate for the Federal Republic of Nigeria with a
synchronized live ticker, a published uncertainty band, 36 states + FCT, and AI-verified
institutional signals from NPC, NIMC and NBS.

> **Estimates, not enumeration.** Nigeria's last census was in 2006. Every figure here is a model
> output with a dated anchor, cited inputs and a confidence margin — never presented as a count.

**Live on Vercel:** [naijacensor.vercel.app](https://naijacensor.vercel.app) (frontend) ·
[naijacensor-api.vercel.app/api/v1/health](https://naijacensor-api.vercel.app/api/v1/health) (API).
Both deployments build from `main`; see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) §0 for the
serverless caveats that apply to the live instance.

---

## What's inside

| Layer | Technology | Notes |
|---|---|---|
| Frontend | Next.js 14 (App Router), TypeScript, Tailwind CSS, Lucide | SSR first paint, 100 ms client ticker, no polling |
| Backend | Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2 | Typed REST API, OpenAPI docs at `/api/docs` |
| Engine | Inverse-variance ensemble + velocity model | Pure, unit-tested functions (`backend/app/engine.py`) |
| Scheduling | APScheduler | 6-hourly news ingestion, 30-day dataset refresh |
| Storage | SQLite by default, PostgreSQL 16 in production | Supabase/Render compatible; Redis optional |
| AI | Gemini 2.5 Flash structured outputs | Deterministic heuristic extractor as fallback |

### Implemented requirements

| ID | Requirement | Where |
|---|---|---|
| FR-01 | Synchronized live ticker, ± confidence margin | `LiveTicker.tsx`, `GET /api/v1/population/live` |
| FR-02 | Births / deaths / migration today + year-to-date | `VitalStatsGrid.tsx`, engine `day_and_year_stats` |
| FR-03 | Inverse-variance ensemble + published 95% interval | `engine.combine_ensemble`, `data/calibration.json` |
| FR-04 | AI news ingestion with a verification gate | `services/news.py`, Gemini schema, `POST /internal/sync` |
| FR-05 | 36 states + FCT explorer, **live per-state counts** (sort, filter, export) | `StateExplorer.tsx`, `GET /api/v1/population/states` |
| FR-06 | Methodology & source transparency | `/methodology`, `GET /api/v1/methodology` |
| SEO | 41 indexable URLs, Dataset/FAQ/ItemList/Breadcrumb structured data, per-state pages, sitemap, robots, 1200×630 social card | `src/app/sitemap.ts`, `src/lib/seo.ts`, [docs/SEO.md](docs/SEO.md) |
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
make test       # 44 backend tests + hydration check
make build      # production frontend build
```

The API docs are proxied at `/api-docs`; raw JSON is available under `/engine/*`.

---

## The model

Each source is first advanced from its own vintage to a common reference date
at its own latest growth rate, then combined by inverse variance:

```
Pᵢ(t)     = Pᵢ(as_ofᵢ) · (1 + gᵢ)^years(t − as_ofᵢ)
wᵢ        = (1/σᵢ²) / Σⱼ(1/σⱼ²)          (single weight capped at 45%)
P_ref     = Σ wᵢ · Pᵢ(t_ref)
V_net     = (births − deaths + net_migration) / 31,536,000
P_live(t) = P_ref + (t_now_utc − T_ref_utc) × V_net
```

Dated members (full provenance in [`docs/DATA_SOURCES.md`](docs/DATA_SOURCES.md)):

| Member | Printed value | As of | Aligned to today | σ | Weight |
|---|---:|---|---:|---:|---:|
| UN WPP 2024, medium variant | 242,431,832 | 2026-07 | 244,639,270 | ±3.0% + floor | 17.2% |
| World Bank `SP.POP.TOTL` | 237,527,782 | 2025-07 | 244,701,878 | ±2.0% + floor | 33.0% |
| GRID3/WorldPop v3.0 bottom-up | 237,345,980 | 2025-07 | 244,448,709 | ±1.08% + floor | 45.0% |
| NPC/NBS 2022 projection | 216,783,400 | 2022-03 | 243,597,965 | ±6.0% + floor | 4.8% |

→ ensemble **244,523,818**, 95% interval **238,615,464 – 250,432,172** (±2.42%),
net velocity **0.1563 people/second** from UN WPP 2026 births 7,711,752 / deaths
2,780,783 / net migration −2,810.

The interval is a Monte-Carlo 95% band from 20,000 draws, with a 1.2% shared
uncertainty floor so correlated sources cannot pose as independent measurements,
a **±2.0% floor** because no census has been held since 2006, and a ±4.0% cap.
The point estimate is the exact analytic mean — Monte-Carlo noise never reaches
the ticker.

State rows start from the official NPC/NBS **2022** projections, are advanced at
each state's own 2006→2022 compound growth rate, then scaled pro-rata so all 37
rows sum *exactly* to the national ensemble. The 2006 census stays visible as a
reference column. Density uses official land areas; fertility and median age are
labelled zone-level NDHS 2023-24 models, not official state statistics.

**Every state counts live too.** Raw velocity is `population × state growth`;
that vector is rescaled so the 37 rates sum exactly to the national
`V_net` (0.15627/s). Differential growth survives — Kano moves at 0.0128/s,
Lagos 0.0085/s, because Kano's projection implies faster growth — while the live
state counts always reconcile with the national ticker at any instant. Each row
carries `net_per_second`, `anchor_timestamp` and `live_population`; the UI ticks
them at 1 Hz from the server snapshot.

### Accuracy, honestly

- Three of the four members lean on UN WPP (the World Bank series is harmonised;
  GRID3 is rescaled to the UN control total). The shared floor exists for that.
- NIMC's ~142 million enrolments and ~100 million issued NINs measure
  registration, not residence, so they are reference points — never a member.
- ±2% on 244.5 million is about ±5 million people. That is the credible ceiling
  until Nigeria publishes a new census; a narrower claim would be false
  precision.

### Guardrails

- AI-extracted news **never** mutates the ticker automatically.
- Automated syncs may not move the anchor more than **5%** without approval; every change is
  written to `calibration_audit` with actor + reason.
- Verified signals require credibility ≥ 0.55 **and** a high-trust domain (.gov.ng, UN, World Bank,
  IOM, DHS) — or an explicit admin approval.
- A failed UN/World Bank/HDX fetch logs a `fallback` audit row and keeps the dated dataset; the
  ticker never breaks because a third party is down.

---

## API

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/population/live` | server UTC, anchor, current population, velocity, flows, CI, milestone |
| GET | `/api/v1/population/states` | 37 rows, each with a live rate + count · `?zone=South West&sort=-density_per_km2` |
| GET | `/api/v1/population/states/{code}` | single state profile (`LA`, `KN`, …) |
| GET | `/api/v1/population/zones` | six geopolitical rollups |
| GET | `/api/v1/news/verified` | paginated verified signals · `?category=` `?agency=` |
| GET | `/api/v1/news/signals` | all signals incl. unverified, for transparency |
| POST | `/api/v1/news/{id}/approve` | admin approval gate |
| GET | `/api/v1/methodology` | weights, formulas, sources, guardrails as JSON |
| GET | `/api/v1/data/provenance` | every dated input, license, reference point and caveat |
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
  "server_utc": "2026-12-10T19:20:54.990Z",
  "anchor_population": 244523818,
  "current_population": 244523819,
  "confidence_margin": 0.0242,
  "ci_level": 0.95,
  "confidence_band": { "low": 238606342, "high": 250441295 },
  "net_per_second": 0.15627,
  "annual_flows": { "births": 7711752, "deaths": 2780783, "net_migration": -2810 },
  "today": { "births": 17033, "deaths": 6142, "net_migration": -6, "net_growth": 10885 },
  "data_vintage": "2026-12-10",
  "sources_count": 4,
  "precision": { "weighted_sd": 3010231, "draws": 20000, "applied_floor": null }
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
cd backend  && .venv/bin/python -m pytest -q    # 44 passed
cd frontend && npx tsc --noEmit                 # strict type check
cd frontend && npm run test:hydration           # SSR vs client render parity
cd frontend && npm run build                    # production build
```

Coverage includes source-alignment maths, inverse-variance weighting, the weight cap, Monte-Carlo
interval floors/caps and determinism, velocity/flow maths, exact state allocation, dataset
provenance integrity (dated members, licenses, official census totals), zone rollups, sort/filter
behaviour, the verification gate, admin auth, graceful sync failure, and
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
│   │   ├── dataset.py         # dated calibration loader (JSON → typed models)
│   │   ├── data/              # calibration.json, states.json
│   │   ├── seed_data.py       # offline news fixtures only
│   │   ├── seed.py            # idempotent bootstrap
│   │   ├── scheduler.py       # APScheduler jobs
│   │   ├── routers/           # population, news, internal
│   │   └── services/          # model state, sources, AI news pipeline
│   ├── scripts/               # import_grid3.py, refresh_calibration.py
│   ├── tests/                 # 44 tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── app/               # layout, page, methodology, error/loading, robots, sitemap
│       ├── components/        # ticker, vitals, state explorer, signals, dial, sources
│       ├── scripts/           # hydration regression check
│       └── lib/               # typed API client + formatters
├── docs/DATA_SOURCES.md       # every source, vintage, license, caveat
├── docs/DEPLOYMENT.md
├── render.yaml
└── Makefile
```

---

## Deployment

- **Frontend → Vercel**: root directory `frontend`, set `BACKEND_URL` to the public API and
  `ADMIN_TOKEN` to the same secret as the backend.
- **Backend → Vercel (all-Vercel)**: root directory `backend`; Vercel's FastAPI preset serves
  `api/index.py`. `VERCEL=1` switches the database to `/tmp` and disables APScheduler automatically.
  No rewrites — see [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) §1b.
- **Backend → Render / Cloud Run (durable)**: `backend/Dockerfile` is production-ready; `render.yaml`
  wires a Postgres instance, generated admin token and health check.
- **Database → Supabase**: paste the pooled Postgres DSN into `DATABASE_URL`; tables are created on
  boot and the seed is idempotent.

Details and a checklist: [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

The source specification is archived at [`docs/PRD-v1.0.pdf`](docs/PRD-v1.0.pdf).

---

## Known limitations

- The calibration is a **dated dataset**, not a live pull. Values were retrieved on 2026-12-10 and
  every member keeps its publisher's vintage; `scripts/refresh_calibration.py` (or
  `POST /api/v1/internal/sync` with egress) refreshes the World Bank/UN members under the 5% drift
  guardrail.
- The build sandbox has no outbound Python HTTP, so the live fetchers exercise their fallback path.
  Data acquisition was done over HTTPS and transcribed into the versioned JSON with retrieval dates;
  the refresh script is the supported path where egress exists.
- Provisional numbers move: the 2023 census was postponed, NIMC enrolment is not residence, and
  World Bank/GRID3 totals are UN-harmonised. See [`docs/DATA_SOURCES.md`](docs/DATA_SOURCES.md).
- NPC/NBS/NIMC HTML scrapers need selectors updated when those portals change; the RSS + API paths
  are the stable ones.
- A real census release should replace the ensemble outright — the admin calibration +
  `calibration_audit` trail exists for exactly that moment.

## License

Code MIT. Methodology and published figures CC BY 4.0 — cite “NaijaCensor, inverse-variance
ensemble estimate, anchor timestamp + 95% interval”. Source datasets keep their own licenses
(UN WPP CC BY 3.0 IGO, World Bank and WorldPop CC BY 4.0, NPC/NBS government publication).
