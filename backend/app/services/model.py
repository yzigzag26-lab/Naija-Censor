"""Model state: active calibration row, live payload, states, zones, methodology."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import engine
from ..config import settings
from ..db import cache
from ..models import CalibrationAudit, DataSourceSync, ModelParameters, StateDemographics
from ..seed_data import ENSEMBLE_SNAPSHOTS, VITAL_ANNUAL, ZONE_ORDER

SORT_ALIASES = {
    "population": "population_estimate",
    "name": "state_name",
    "growth": "annual_growth_rate",
    "density": "density_per_km2",
    "fertility": "fertility_rate",
    "median_age": "median_age",
    "share": "share_of_national",
    "zone": "geopolitical_zone",
}


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# --------------------------------------------------------------------------
# Model parameters
# --------------------------------------------------------------------------
def members() -> list[engine.EnsembleMember]:
    return engine.build_members(ENSEMBLE_SNAPSHOTS)


def anchor_result() -> engine.AnchorResult:
    return engine.compute_anchor(members())


def get_active_params(db: Session) -> ModelParameters:
    cached = cache.get("naija:active_params")
    if cached:
        return ModelParameters(
            id=cached["id"],
            anchor_timestamp=datetime.fromisoformat(cached["anchor_timestamp"]),
            anchor_population=cached["anchor_population"],
            births_per_second=cached["births_per_second"],
            deaths_per_second=cached["deaths_per_second"],
            net_migration_per_second=cached["net_migration_per_second"],
            confidence_margin=cached["confidence_margin"],
            calibration_notes=cached.get("calibration_notes"),
            weights_json=cached.get("weights_json"),
            ensemble_json=cached.get("ensemble_json"),
            is_active=True,
        )

    row = db.scalars(
        select(ModelParameters).where(ModelParameters.is_active.is_(True)).order_by(ModelParameters.id.desc())
    ).first()
    if row is None:
        raise RuntimeError("no active model parameters — run the seeder")
    cache.set(
        "naija:active_params",
        {
            "id": row.id,
            "anchor_timestamp": engine.ensure_utc(row.anchor_timestamp).isoformat(),
            "anchor_population": row.anchor_population,
            "births_per_second": row.births_per_second,
            "deaths_per_second": row.deaths_per_second,
            "net_migration_per_second": row.net_migration_per_second,
            "confidence_margin": row.confidence_margin,
            "calibration_notes": row.calibration_notes,
            "weights_json": row.weights_json,
            "ensemble_json": row.ensemble_json,
        },
        ttl=120,
    )
    return row


def active_rates(params: ModelParameters) -> dict[str, float]:
    net = params.births_per_second - params.deaths_per_second + params.net_migration_per_second
    return {
        "births_per_second": params.births_per_second,
        "deaths_per_second": params.deaths_per_second,
        "net_migration_per_second": params.net_migration_per_second,
        "net_per_second": net,
    }


def data_mode(db: Session) -> str:
    since = utcnow() - timedelta(days=30)
    hit = db.scalars(
        select(DataSourceSync)
        .where(DataSourceSync.status == "ok", DataSourceSync.fetched_at >= since)
        .limit(1)
    ).first()
    return "live" if hit else "bundled"


# --------------------------------------------------------------------------
# Live payload (FR-01, FR-02)
# --------------------------------------------------------------------------
def live_payload(db: Session) -> dict:
    params = get_active_params(db)
    anchor_at = engine.ensure_utc(params.anchor_timestamp)
    now = utcnow()
    rates = active_rates(params)
    current = engine.population_at(params.anchor_population, anchor_at, rates["net_per_second"], now)
    stats = engine.day_and_year_stats(now, rates)
    margin = params.confidence_margin or 0.018

    return {
        "server_utc": now,
        "anchor_timestamp": anchor_at,
        "anchor_population": params.anchor_population,
        "current_population": int(round(current)),
        "confidence_margin": margin,
        "confidence_band": {
            "low": int(round(current * (1 - margin))),
            "high": int(round(current * (1 + margin))),
        },
        "net_per_second": rates["net_per_second"],
        "births_per_second": rates["births_per_second"],
        "deaths_per_second": rates["deaths_per_second"],
        "net_migration_per_second": rates["net_migration_per_second"],
        "annual_flows": {
            "births": int(round(rates["births_per_second"] * engine.SECONDS_PER_YEAR)),
            "deaths": int(round(rates["deaths_per_second"] * engine.SECONDS_PER_YEAR)),
            "net_migration": int(round(rates["net_migration_per_second"] * engine.SECONDS_PER_YEAR)),
        },
        "today": stats["today"],
        "year_to_date": {
            k: v for k, v in stats["year_to_date"].items()
        },
        "day_bounds_utc": stats["day_bounds_utc"],
        "year_bounds_utc": stats["year_bounds_utc"],
        "next_milestone": engine.next_milestone(current, rates["net_per_second"]),
        "calibration_notes": params.calibration_notes,
        "data_mode": data_mode(db),
        "cache_backend": cache.backend,
    }


# --------------------------------------------------------------------------
# States + zones (FR-05)
# --------------------------------------------------------------------------
def refresh_states(db: Session, national_population: int, reference_year: int | None = None) -> int:
    """Rebuild state rows so they sum to the national anchor."""
    reference_year = reference_year or utcnow().year
    rows = db.scalars(select(StateDemographics)).all()
    payload = [
        {
            "state_code": r.state_code,
            "census_2006_population": r.census_2006_population or r.population_estimate,
            "annual_growth_rate": r.annual_growth_rate,
            "land_area_km2": r.land_area_km2,
        }
        for r in rows
    ]
    if not payload:
        return 0

    allocated = {a["state_code"]: a for a in engine.allocate_states(payload, national_population, reference_year)}
    for row in rows:
        alloc = allocated[row.state_code]
        row.population_estimate = alloc["population_estimate"]
        row.updated_at = utcnow()
    db.commit()
    cache.invalidate("naija:states")
    return len(rows)


def states_query(db: Session, zone: str | None = None, sort: str | None = None) -> list[dict]:
    rows = db.scalars(select(StateDemographics)).all()
    national = get_active_params(db).anchor_population
    out = []
    for r in rows:
        density = round(r.population_estimate / r.land_area_km2, 1) if r.land_area_km2 else None
        out.append(
            {
                "state_code": r.state_code,
                "state_name": r.state_name,
                "capital": r.capital,
                "geopolitical_zone": r.geopolitical_zone,
                "population_estimate": r.population_estimate,
                "annual_growth_rate": r.annual_growth_rate,
                "fertility_rate": r.fertility_rate,
                "median_age": r.median_age,
                "land_area_km2": r.land_area_km2,
                "density_per_km2": density,
                "share_of_national": round(r.population_estimate / national, 6),
                "census_2006_population": r.census_2006_population,
                "source_tag": r.source_tag,
                "updated_at": (
                    engine.ensure_utc(r.updated_at).isoformat(timespec="milliseconds").replace("+00:00", "Z")
                    if r.updated_at
                    else None
                ),
            }
        )

    if zone:
        needle = zone.strip().lower()
        out = [s for s in out if s["geopolitical_zone"].lower() == needle]

    key = (sort or "-population_estimate").strip()
    descending = key.startswith("-")
    field = SORT_ALIASES.get(key.lstrip("-"), key.lstrip("-"))
    if out and field not in out[0]:
        field = "population_estimate"
    # Sort on the value, then (stably) push nulls to the bottom.
    out.sort(key=lambda s: s.get(field) if s.get(field) is not None else 0, reverse=descending)
    out.sort(key=lambda s: s.get(field) is None)
    return out


def zones_payload(db: Session) -> list[dict]:
    states = states_query(db, sort="-population_estimate")
    national = sum(s["population_estimate"] for s in states) or 1
    zones = []
    for zone in ZONE_ORDER:
        members_ = [s for s in states if s["geopolitical_zone"] == zone]
        if not members_:
            continue
        pop = sum(s["population_estimate"] for s in members_)
        growth = sum(s["annual_growth_rate"] * s["population_estimate"] for s in members_) / pop
        densities = [s["density_per_km2"] for s in members_ if s["density_per_km2"]]
        ages = [s["median_age"] for s in members_ if s["median_age"]]
        zones.append(
            {
                "zone": zone,
                "population": pop,
                "share_of_national": round(pop / national, 6),
                "states": len(members_),
                "growth_rate_weighted": round(growth, 2),
                "avg_density": round(sum(densities) / len(densities), 1) if densities else None,
                "avg_median_age": round(sum(ages) / len(ages), 1) if ages else None,
            }
        )
    return zones


# --------------------------------------------------------------------------
# Methodology (FR-06)
# --------------------------------------------------------------------------
def methodology_payload(db: Session) -> dict:
    params = get_active_params(db)
    anchor = anchor_result()
    return {
        "formula": (
            "P_anchor = 0.40·P_grid3 + 0.30·P_un_medium + 0.20·P_admin + 0.10·P_migration_adjusted"
        ),
        "velocity_formula": (
            "V_net = (Annual_Births_NDHS − Annual_Deaths_NDHS + Annual_Net_Migration) / 31,536,000"
        ),
        "live_formula": "P_live(t) = P_anchor + (t_now_utc − T_anchor_utc) × V_net",
        "weights": {m.key: m.weight for m in anchor.members},
        "members": [m.as_dict() for m in anchor.members],
        "anchor_population": params.anchor_population,
        "anchor_timestamp": params.anchor_timestamp,
        "weighted_sd": round(anchor.weighted_sd),
        "confidence_margin": params.confidence_margin,
        "confidence_method": (
            "Weighted standard deviation of the four ensemble members around the weighted "
            "mean (√Σ wᵢ(xᵢ − x̄)²), floored at 1.2% and capped at 3.0% so the published "
            "band never overstates precision."
        ),
        "vital_assumptions": VITAL_ANNUAL,
        "state_allocation_method": (
            "State 2006 census counts are projected with state-specific growth rates and "
            "then scaled pro-rata so the 36 states + FCT sum exactly to the national anchor. "
            "Density = population ÷ land area."
        ),
        "guardrails": [
            "AI-extracted news never mutates the ticker automatically.",
            "Only .gov.ng, UN, World Bank, IOM and DHS domains (or explicit admin approval) can publish as verified.",
            "An automated sync may not move the anchor more than 5% without human approval.",
            "Every calibration change is written to calibration_audit with actor + reason.",
            "External API failures fall back to the last bundled snapshot instead of breaking the ticker.",
        ],
        "verification_policy": (
            "Credibility ≥ 0.55 AND a high-trust domain (or admin approval) are required for "
            "is_verified = true. Unverified signals are retained for transparency but excluded "
            "from every model input."
        ),
        "ai_extraction_schema": {
            "is_relevant_to_nigeria_demographics": "boolean",
            "agency_or_source": "string — NPC | NIMC | NBS | UN | IOM | Other",
            "metric_category": "BIRTH_REGISTRY | NIN_TOTAL | CENSUS | MIGRATION | STATE_ESTIMATE | OTHER",
            "extracted_numeric_value": "integer | null",
            "summary_one_sentence": "string",
            "credibility_score": "float 0.0–1.0",
        },
        "sync_cadence": {
            "UN Population Division": "monthly",
            "World Bank Open Data": "monthly",
            "GRID3 / WorldPop (HDX)": "quarterly",
            "NPC / NBS / NIMC portals": f"every {settings.institutional_sync_hours} hours",
            "Nigerian news RSS": f"every {settings.news_sync_hours} hours",
        },
        "source_links": [
            {"label": "UN Data Portal (Nigeria, location 566)", "url": "https://population.un.org/dataportal/"},
            {"label": "World Bank Open Data — NGA", "url": "https://data.worldbank.org/country/nigeria"},
            {"label": "GRID3 Nigeria on HDX", "url": "https://data.humdata.org/organization/grid3"},
            {"label": "WorldPop Nigeria", "url": "https://www.worldpop.org/"},
            {"label": "NPC — National Population Commission", "url": "https://nationalpopulation.gov.ng/"},
            {"label": "NBS — National Bureau of Statistics", "url": "https://nigerianstat.gov.ng/"},
            {"label": "NIMC — National Identity Management Commission", "url": "https://nimc.gov.ng/"},
            {"label": "NDHS — DHS Program", "url": "https://dhsprogram.com/"},
            {"label": "IOM DTM Nigeria", "url": "https://dtm.iom.int/nigeria"},
        ],
    }


# --------------------------------------------------------------------------
# Calibration
# --------------------------------------------------------------------------
def apply_calibration(
    db: Session,
    *,
    anchor_population: int,
    births_per_second: float,
    deaths_per_second: float,
    net_migration_per_second: float,
    confidence_margin: float,
    notes: str,
    actor: str = "system",
) -> ModelParameters:
    previous = db.scalars(
        select(ModelParameters).where(ModelParameters.is_active.is_(True)).order_by(ModelParameters.id.desc())
    ).first()
    previous_anchor = previous.anchor_population if previous else None

    db.query(ModelParameters).filter(ModelParameters.is_active.is_(True)).update({"is_active": False})
    row = ModelParameters(
        anchor_timestamp=utcnow(),
        anchor_population=anchor_population,
        births_per_second=births_per_second,
        deaths_per_second=deaths_per_second,
        net_migration_per_second=net_migration_per_second,
        confidence_margin=confidence_margin,
        calibration_notes=notes,
        weights_json=json.dumps({m.key: m.weight for m in members()}),
        ensemble_json=json.dumps({m.key: m.value for m in members()}),
        is_active=True,
    )
    db.add(row)
    db.flush()
    db.add(
        CalibrationAudit(
            model_parameters_id=row.id,
            previous_anchor=previous_anchor,
            new_anchor=anchor_population,
            actor=actor,
            reason=notes,
        )
    )
    db.commit()
    cache.invalidate()
    refresh_states(db, anchor_population)
    return row
