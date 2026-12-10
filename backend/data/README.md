# Data directory

Runtime artefacts live here and are git-ignored:

- `naija_censor.db` — the SQLite database used when `DATABASE_URL` is unset.
- Imported CSVs (GRID3 / WorldPop exports) used by `scripts/import_grid3.py`.

## Using real bottom-up data

1. Download a GRID3 Nigeria or WorldPop Nigeria CSV from
   [HDX](https://data.humdata.org/organization/grid3) (LGA-level totals are ideal).
2. Inspect the header and confirm the state and population column names.
3. Dry-run the importer, then apply:

```bash
cd backend
.venv/bin/python scripts/import_grid3.py data/grid3_nigeria_lga.csv \
  --state-column ADM1_EN --population-column T_TL \
  --source-tag "GRID3 v4.1 · LGA summed to state" --dry-run

.venv/bin/python scripts/import_grid3.py data/grid3_nigeria_lga.csv \
  --state-column ADM1_EN --population-column T_TL \
  --source-tag "GRID3 v4.1 · LGA summed to state"
```

The importer rescales state totals to the national anchor by default so the
state table always sums to the ticker. Pass `--no-scale` to keep raw totals.

Then update the ensemble member itself so the anchor reflects the new source:
edit `app/data/calibration.json` (the dated dataset) and run
`POST /api/v1/internal/recalibrate`, or re-run `scripts/refresh_calibration.py`
which pulls the World Bank / UN members over HTTPS.

## Two data directories

| Path | Contents | Versioned |
|---|---|---|
| `backend/app/data/` | `calibration.json` + `states.json` — the reviewed dataset the engine builds from | **yes** |
| `backend/data/` | runtime SQLite database and imported CSVs | no (git-ignored) |

Every value in `app/data/*.json` carries a source URL, vintage, retrieval date
and license. `docs/DATA_SOURCES.md` explains how they combine and where the
precision ceiling comes from.
