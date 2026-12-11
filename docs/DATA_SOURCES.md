# Data sources, vintages and precision

This document is the audit trail for every number that reaches the ticker. The
machine-readable equivalent lives in two versioned files:

| File | Contents |
|---|---|
| `backend/app/data/calibration.json` | Ensemble members, vital flows, reference points, uncertainty settings |
| `backend/app/data/states.json` | 36 states + FCT: 2006 census, NPC/NBS 2022 projection, growth, area |

Retrieval recorded here: **2026-12-10** (UTC). Dataset vintage: **2026-12-10**.
Anything fetched from a third party keeps the publisher's own vintage in
`as_of`; nothing is silently re-dated.

---

## 1. Ensemble members

The engine advances every member from its own vintage to the reference date,
then combines them by inverse variance. "Printed value" is exactly what the
publisher reports; "aligned" is that value carried to 2026-12-10 at the
publisher's own latest annual growth.

| Key | Publisher & dataset | Printed value | As of | Growth used | Aligned to today | σ (1σ) | Weight |
|---|---|---:|---|---:|---:|---:|---:|
| `un_wpp_2024` | UN DESA Population Division, **World Population Prospects 2024**, medium variant, Nigeria (location 566) | 242,431,832 | 2026-07-01 | 2.065%/yr | 244,639,270 | ±3.0% + floor | 17.2% |
| `world_bank_pop` | **World Bank Open Data**, `SP.POP.TOTL` (NGA), API last updated 2026-11-11 | 237,527,782 | 2025-07-01 | 2.084%/yr | 244,701,878 | ±2.0% + floor | 33.0% |
| `grid3_worldpop` | **WorldPop / GRID3 Nigeria v3.0** (released 2025-08-29), bottom-up 2025 estimate | 237,345,980 | 2025-07-01 | 2.065%/yr | 244,448,709 | ±1.08% + floor | 45.0% (capped) |
| `npc_2022` | **NPC/NBS 2022 projections**, national total, advanced at NPC's 2.5%/yr | 216,783,400 | 2022-03-21 | 2.5%/yr | 243,597,965 | ±6.0% + floor | 4.8% |

Ensemble mean: **244,523,818** at 2026-12-10 (seed 20261210, 20,000 draws).
Published 95% interval: **238,615,464 – 250,432,172** (±2.42%).

### Links

- UN WPP 2024 — <https://population.un.org/wpp/> (CC BY 3.0 IGO)
- World Bank `SP.POP.TOTL` — <https://data.worldbank.org/indicator/SP.POP.TOTL?locations=NG> (CC BY 4.0)
- GRID3/WorldPop v3.0 release statement — <https://data.worldpop.org/repo/wopr/NGA/population/v3.0/NGA_population_v3_0_README.pdf> (CC BY 4.0)
- GRID3 Nigeria on HDX — <https://data.humdata.org/organization/grid3>
- NPC 2022 projections as published by NBS, compiled at <https://www.citypopulation.de/en/nigeria/cities/> (government publication)

### Why these members and not others

- **World Bank and UN are not independent.** The World Bank population series is
  harmonised with UN WPP; GRID3's national control total is rescaled to the UN
  WPP 2025 figure of 237,527,782. Treating them as independent measurements
  would shrink the interval artificially, which is why a **1.2% shared
  uncertainty floor** is added to every member before weighting.
- **GRID3 is the most precise about *where* people live and the least
  independent about *how many* there are.** Its published 95% CI
  (233,596,990 – 243,655,702) is a model interval conditional on the UN control
  total. It earns a high weight for spatial structure, not for national truth.
- **NPC/NBS is official but inherits a disputed base.** Its 2022 projection is
  216,783,400 versus the UN's 223,150,896 for the same year. State governments
  dispute it further (Lagos self-reports above 20 million against a 13.5 million
  projection). Hence the wide ±6% prior and the small weight.
- **NIMC is not a population total.** Enrolments reached ~142 million by
  September 2026, but the World Bank ID4D review puts *issued* NINs near 100
  million against a 180 million target as of 2026-09-30. Enrolment ≠ unique
  person ≠ resident population. It is published as a reference point and a
  coverage signal, never as an ensemble member.

---

## 2. Vital flows (velocity)

| Flow | 2026 value | Source |
|---|---:|---|
| Births | 7,711,752 | UN WPP 2024, medium variant, calendar year 2026 |
| Deaths | 2,780,783 | UN WPP 2024, medium variant, calendar year 2026 |
| Net migration | −2,810 | UN WPP 2024, medium variant, calendar year 2026 |
| **Net growth** | **4,928,159** | derived |
| Net per second | 0.15627 | ÷ 31,536,000 |

Cross-checks from the World Bank API (2024, last non-null year):

- Crude birth rate `SP.DYN.CBRT.IN` = **32.493** per 1,000
- Crude death rate `SP.DYN.CDRT.IN` = **11.641** per 1,000
- Implied natural increase = 20.85 per 1,000 ≈ **2.085%/yr**, consistent with the
  UN flow totals applied to a ~244.5 million base (2.02%/yr).

The API exposes this comparison as `precision.growth_check`, so a future
mismatch between the anchor and the flow counters is visible rather than hidden.

**Retrieval note.** The UN WPP bulk download and Data Portal were not reachable
from the build sandbox (Python egress is blocked there), so the 2026 flow counts
were transcribed from WPP-derived tables and then checked against the World Bank
rates above; the 2023–2025 UN totals match the World Bank API exactly. Where
egress exists, `scripts/refresh_calibration.py` pulls the population members
directly. The next WPP revision should be transcribed the same way — by hand,
with the vintage changed — because there is no stable JSON endpoint for the
birth/death/migration counts.

---

## 3. State allocation

Base: the official NPC/NBS **2022** state projections (37 rows, summing to
216,783,400 nationally; the published rows are rounded to the nearest 100 and
sum to 216,798,900 — 0.007% high). The 2006 census column is retained as a
reference and sums to exactly **140,431,790**.

Method:

1. For each state, compute compound growth `g = (P_2022 / P_2006)^(1/16) − 1`.
2. Advance `P_2022` to today at `g`.
3. Scale the 37-row vector pro-rata so it sums *exactly* to the national
   ensemble mean.

Live rates: each state's raw velocity is `P_2022→today × state growth`, then the
37-row vector is rescaled so it sums exactly to the national `V_net`. That keeps
differential growth (Kano 0.0128/s, Lagos 0.0085/s) while guaranteeing the state
table reconciles with the national ticker at any instant.

Fertility and median age are **zone-level model estimates** from NDHS 2023-24
(NW 6.3 / 16.4y, NE 5.9 / 16.6y, NC 5.1 / 18.0y, SW 4.3 / 20.6y, SE 4.4 / 21.3y,
SS 4.2 / 20.4y) and are labelled as modelled in the API (`growth_source`,
`source_tag`), not as official state statistics. Land areas are the official
state areas used for density.

---

## 4. Uncertainty: how the interval is built

1. `σᵢ = Pᵢ · √(sd_relᵢ² + floor²)` with `floor = 1.2%`.
2. `wᵢ ∝ 1/σᵢ²`, renormalised with a **45% cap** on any single source.
3. Point estimate = the exact analytic inverse-variance mean (no Monte-Carlo
   noise in the ticker).
4. Interval = 2.5th–97.5th percentile of 20,000 draws (fixed seed 20261210).
5. The band is **never narrower than ±2.0%** (census-gap floor) and **never
   wider than ±4.0%**.

Current result: ±2.42%. That is deliberately not a sampling error. It is a
statement about how much credible published estimates disagree in the absence of
an enumeration.

### Why the band cannot honestly be narrower

- The last census was **2006**; the 2023 census was postponed.
- The 2006 total (140,431,790) is itself disputed.
- The best independent check (GRID3 v3.0) has a ±2.1% interval *before* the
  shared-uncertainty floor is applied.
- Administrative counts (NIMC) measure registration, not residence.

A ±2% band on ~244.5 million is roughly ±5 million people — the honest state of
the art until a new census is published.

---

## 5. Refresh procedure

```bash
cd backend
.venv/bin/python scripts/refresh_calibration.py --dry-run   # diff against live APIs
.venv/bin/python scripts/refresh_calibration.py             # write calibration.json
.venv/bin/python -c "from app.seed import bootstrap; bootstrap()"
```

The script refuses implausible totals, leaves the UN member untouched if the UN
Data Portal is unreachable, and never edits the vital-flow block (WPP bulk data
has no stable JSON endpoint — update it by hand and change `vital.as_of`).

`POST /api/v1/internal/sync` does the same thing at runtime under a **5% anchor
drift guardrail**: a larger move is audited and withheld for admin approval
(`POST /api/v1/internal/recalibrate`). Refreshing this dataset moved the anchor
from 232,718,100 to 244,523,818 (+5.1%), which is exactly the kind of change
the guardrail exists to surface.

---

## 6. Known limitations

1. **No post-2006 enumeration.** Everything is a projection or a model.
2. **Correlated sources.** Three of four members lean on UN WPP. The shared
   floor mitigates but does not eliminate this.
3. **State-level precision is weaker than national.** State shares come from
   NPC projections that state governments dispute.
4. **Fertility/median age are zone models**, not state observations.
5. **News never moves the number.** Verified signals are evidence for human
   review; only a calibration (sync + guardrail, or admin) changes the ticker.
6. **Vital flows lag.** WPP 2026 counts are annual, not real-time; conflict,
   epidemic and displacement shocks appear in the counters only after a
   revision.
