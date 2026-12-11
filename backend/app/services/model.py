"""Model state: active calibration row, live payload, states, zones, methodology."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import dataset, engine
from ..config import settings
from ..db import cache
from ..models import CalibrationAudit, DataSourceSync, ModelParameters, StateDemographics

SORT_ALIASES = {
    "population": "population_estimate",
    "name": "state_name",
    "growth": "annual_growth_rate",
    "density": "density_per_km2",
    "fertility": "fertility_rate",
    "median_age": "median_age",
    "share": "share_of_national",
    "zone": "geopolitical_zone",
    "census": "census_2006_population",
    "projection": "projection_2022_population",
}

ZONE_ORDER = ["North West", "North East", "North Central", "South West", "South East", "South South"]

CACHE_KEY = "naija:active_params"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# --------------------------------------------------------------------------
# Ensemble
# --------------------------------------------------------------------------
def ensemble_at(target: date) -> engine.AnchorResult:
    """Combine every dated source after advancing it to `target`."""
    cal = dataset.calibration()
    members = engine.members_from_dataset(
        cal.members, target, shared_floor=cal.shared_uncertainty_floor
    )
    monte_carlo = cal.monte_carlo
    return engine.combine_ensemble(
        members,
        shared_floor=cal.shared_uncertainty_floor,
        max_single_weight=cal.max_single_weight,
        draws=int(monte_carlo.get("draws", 20_000)),
        seed=int(monte_carlo.get("seed", 20261210)),
        interval=float(monte_carlo.get("interval", 0.95)),
        census_floor=cal.census_gap_floor_margin,
        max_margin=cal.max_margin,
    )


def anchor_result() -> engine.AnchorResult:
    return ensemble_at(utcnow().date())


def members() -> list[engine.EnsembleMember]:
    return anchor_result().members


def calibration_note(anchor: engine.AnchorResult, cal: dataset.Calibration | None = None) -> str:
    cal = cal or dataset.calibration()
    return (
        f"Ensemble of {len(anchor.members)} dated sources advanced to today, combined by "
        f"inverse variance (shared floor {cal.shared_uncertainty_floor:.1%}); "
        f"95% interval ±{anchor.confidence_margin:.2%} "
        f"({anchor.ci_low:,}–{anchor.ci_high:,}). "
        f"Vital flows from {cal.vital.source} ({cal.vital.year}). "
        f"Census gap: no enumeration since 2006, so the band cannot honestly narrow further."
    )


def weights_json(anchor: engine.AnchorResult) -> str:
    return json.dumps({member.key: member.weight for member in anchor.members})


def ensemble_json(anchor: engine.AnchorResult, cal: dataset.Calibration | None = None) -> str:
    cal = cal or dataset.calibration()
    return json.dumps(
        {
            "members": [member.as_dict() for member in anchor.members],
            "method": anchor.method,
            "ci": {"low": anchor.ci_low, "high": anchor.ci_high, "level": anchor.ci_level},
            "vital": {
                "year": cal.vital.year,
                "as_of": cal.vital.as_of.isoformat(),
                "births": cal.vital.births,
                "deaths": cal.vital.deaths,
                "net_migration": cal.vital.net_migration,
                "source": cal.vital.source,
                "url": cal.vital.url,
            },
            "vintage": cal.generated_at,
        }
    )


# --------------------------------------------------------------------------
# Model parameters
# --------------------------------------------------------------------------
def get_active_params(db: Session) -> ModelParameters:
    cached = cache.get(CACHE_KEY)
    if cached:
        return ModelParameters(
            id=cached["id"],
            anchor_timestamp=datetime.fromisoformat(cached["anchor_timestamp"]),
            anchor_population=cached["anchor_population"],
            births_per_second=cached["births_per_second"],
            deaths_per_second=cached["deaths_per_second"],
            net_migration_per_second=cached["net_migration_per_second"],
            confidence_margin=cached["confidence_margin"],
            ci_low=cached.get("ci_low"),
            ci_high=cached.get("ci_high"),
            ci_level=cached.get("ci_level") or 0.95,
            data_vintage=cached.get("data_vintage"),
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
        CACHE_KEY,
        {
            "id": row.id,
            "anchor_timestamp": engine.ensure_utc(row.anchor_timestamp).isoformat(),
            "anchor_population": row.anchor_population,
            "births_per_second": row.births_per_second,
            "deaths_per_second": row.deaths_per_second,
            "net_migration_per_second": row.net_migration_per_second,
            "confidence_margin": row.confidence_margin,
            "ci_low": row.ci_low,
            "ci_high": row.ci_high,
            "ci_level": row.ci_level,
            "data_vintage": row.data_vintage,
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


def stored_ensemble(params: ModelParameters) -> dict:
    if not params.ensemble_json:
        return {}
    try:
        return json.loads(params.ensemble_json)
    except (TypeError, ValueError):
        return {}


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
    margin = params.confidence_margin or dataset.calibration().census_gap_floor_margin
    ensemble = stored_ensemble(params)

    cal = dataset.calibration()
    annual = {
        "births": int(round(rates["births_per_second"] * engine.SECONDS_PER_YEAR)),
        "deaths": int(round(rates["deaths_per_second"] * engine.SECONDS_PER_YEAR)),
        "net_migration": int(round(rates["net_migration_per_second"] * engine.SECONDS_PER_YEAR)),
    }
    consistency = engine.growth_consistency(
        params.anchor_population, annual["births"], annual["deaths"], annual["net_migration"]
    )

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
        "ci_level": params.ci_level or 0.95,
        "net_per_second": rates["net_per_second"],
        "births_per_second": rates["births_per_second"],
        "deaths_per_second": rates["deaths_per_second"],
        "net_migration_per_second": rates["net_migration_per_second"],
        "annual_flows": annual,
        "today": stats["today"],
        "year_to_date": stats["year_to_date"],
        "day_bounds_utc": stats["day_bounds_utc"],
        "year_bounds_utc": stats["year_bounds_utc"],
        "next_milestone": engine.next_milestone(current, rates["net_per_second"], now=now),
        "calibration_notes": params.calibration_notes,
        "data_mode": data_mode(db),
        "data_vintage": params.data_vintage,
        "dataset_generated_at": cal.generated_at,
        "sources_count": len(cal.members),
        "precision": {
            "method": "inverse-variance ensemble + Monte-Carlo interval, floored by the census gap",
            "weights": ensemble.get("members") and {
                member["key"]: member["weight"] for member in ensemble["members"]
            },
            "draws": (ensemble.get("method") or {}).get("draws"),
            "shared_uncertainty_floor": (ensemble.get("method") or {}).get("shared_uncertainty_floor"),
            "applied_floor": (ensemble.get("method") or {}).get("applied_floor"),
            "weighted_sd": (ensemble.get("method") or {}).get("analytics_sd"),
            "growth_check": consistency,
            "caveat": (
                "No Nigerian census has been completed since 2006; the interval reflects "
                "disagreement between published estimates, not sampling error."
            ),
        },
        "cache_backend": cache.backend,
    }


# --------------------------------------------------------------------------
# States + zones (FR-05)
# --------------------------------------------------------------------------
def refresh_states(db: Session, national_population: int, target: date | None = None) -> int:
    """Rebuild state rows so they sum to the national ensemble."""
    target = target or utcnow().date()
    rows = db.scalars(select(StateDemographics)).all()
    payload = []
    for row in rows:
        if not row.projection_2022_population or not row.census_2006_population:
            continue
        payload.append(
            {
                "state_code": row.state_code,
                "census_2006_population": row.census_2006_population,
                "projection_2022_population": row.projection_2022_population,
                "land_area_km2": row.land_area_km2,
            }
        )
    if not payload:
        return 0

    allocated = {item["state_code"]: item for item in engine.allocate_states(payload, national_population, target)}
    for row in rows:
        alloc = allocated.get(row.state_code)
        if not alloc:
            continue
        row.population_estimate = alloc["population_estimate"]
        row.updated_at = utcnow()
    db.commit()
    cache.invalidate("naija:states")
    return len(rows)


def states_query(db: Session, zone: str | None = None, sort: str | None = None) -> list[dict]:
    rows = db.scalars(select(StateDemographics)).all()
    params = get_active_params(db)
    national = params.anchor_population
    anchor_at = engine.ensure_utc(params.anchor_timestamp)
    now = utcnow()
    elapsed = (now - anchor_at).total_seconds()
    national_net = active_rates(params)["net_per_second"]

    anchors = [
        {
            "state_code": r.state_code,
            "population_estimate": r.population_estimate,
            "annual_growth_rate": r.annual_growth_rate,
        }
        for r in rows
    ]
    velocities = engine.state_velocity(anchors, national_net)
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
                "projection_2022_population": r.projection_2022_population,
                "source_tag": r.source_tag,
                "growth_source": r.growth_source,
                "net_per_second": velocities.get(r.state_code, 0.0),
                "anchor_timestamp": engine.iso_ms(anchor_at),
                "live_population": int(
                    round(r.population_estimate + elapsed * velocities.get(r.state_code, 0.0))
                ),
                "updated_at": engine.iso_if_present(r.updated_at),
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
                "net_per_second": round(sum(s.get("net_per_second", 0.0) for s in members_), 6),
                "avg_density": round(sum(densities) / len(densities), 1) if densities else None,
                "avg_median_age": round(sum(ages) / len(ages), 1) if ages else None,
            }
        )
    return zones


# --------------------------------------------------------------------------
# Methodology (FR-06)
# --------------------------------------------------------------------------
def methodology_payload(db: Session) -> dict:
    cal = dataset.calibration()
    params = get_active_params(db)
    ensemble = stored_ensemble(params)
    stored_members = ensemble.get("members") or [m.as_dict() for m in anchor_result().members]
    method = ensemble.get("method") or {}

    return {
        "formula": (
            "P_ref = Σ wᵢ·Pᵢ(t_ref),  wᵢ = (1/σᵢ²) / Σⱼ(1/σⱼ²),  "
            "Pᵢ(t) = Pᵢ(as_ofᵢ)·(1 + gᵢ)^years(t − as_ofᵢ)"
        ),
        "velocity_formula": (
            "V_net = (UN WPP 2026 births − deaths + net migration) / 31,536,000"
        ),
        "live_formula": "P_live(t) = P_ref + (t_now_utc − T_ref_utc) × V_net",
        "weights": {member["key"]: member["weight"] for member in stored_members},
        "members": stored_members,
        "anchor_population": params.anchor_population,
        "anchor_timestamp": params.anchor_timestamp,
        "ci_low": params.ci_low,
        "ci_high": params.ci_high,
        "ci_level": params.ci_level or 0.95,
        "weighted_sd": method.get("analytics_sd") or int(round(anchor_result().weighted_sd)),
        "confidence_margin": params.confidence_margin,
        "confidence_method": (
            "Each source carries its own 1σ uncertainty. A shared floor "
            f"({cal.shared_uncertainty_floor:.1%}) is added so correlated sources cannot pose as "
            "independent measurements, weights are inverse variance with a maximum single weight "
            f"of {cal.max_single_weight:.0%}, and the published interval is the "
            f"{int((params.ci_level or 0.95) * 100)}% Monte-Carlo band from "
            f"{method.get('draws', cal.monte_carlo.get('draws')):,} draws. Because Nigeria has held "
            "no census since 2006, the band is never allowed below ±"
            f"{cal.census_gap_floor_margin:.1%} and never above ±{cal.max_margin:.1%}."
        ),
        "vital_assumptions": {
            "births": cal.vital.births,
            "deaths": cal.vital.deaths,
            "net_migration": cal.vital.net_migration,
            "year": cal.vital.year,
            "as_of": cal.vital.as_of.isoformat(),
            "notes": cal.vital.notes,
            "sources": [{"label": cal.vital.source, "url": cal.vital.url}]
            + [{"label": item["label"], "url": item["url"]} for item in cal.vital.cross_checks],
        },
        "state_allocation_method": (
            "Each state's official NPC/NBS 2022 projection is advanced to today at the state's own "
            "compound growth rate (derived from the 2006 census → 2022 projection pair), then the "
            "37-row vector is scaled pro-rata so it sums exactly to the national ensemble. The 2006 "
            "census count is kept as a reference column. Fertility and median age are zone-level "
            "model estimates from NDHS 2023-24, labelled as modelled rather than official state "
            "statistics. Density = population ÷ land area. Each state also carries a live rate: "
            "raw velocity is population × state growth, rescaled so the 37 rates sum exactly to "
            "the national velocity. Differential growth survives (Kano outpaces Lagos per head) "
            "while the live state counts always reconcile with the national ticker."
        ),
        "guardrails": [
            "AI-extracted news never mutates the ticker automatically.",
            "Only .gov.ng, UN, World Bank, IOM and DHS domains (or explicit admin approval) can publish as verified.",
            "An automated sync may not move the anchor more than 5% without human approval.",
            "A sync that disagrees with the active calibration beyond that guardrail is audited, not applied.",
            "Every calibration change is written to calibration_audit with actor + reason.",
            "External API failures fall back to the last dated dataset instead of breaking the ticker.",
        ],
        "verification_policy": (
            "Credibility ≥ 0.55 AND a high-trust domain (or admin approval) are required for "
            "is_verified = true. Unverified signals are retained for transparency but excluded "
            "from every model input."
        ),
        "ai_extraction_schema": {
            "is_relevant_to_nigeria_demographics": "boolean",
            "agency_or_source": "string — NPC | NIMC | NBS | UN | IOM | Other",
            "metric_category": "string — BIRTH_REGISTRY | NIN_TOTAL | CENSUS | MIGRATION | STATE_ESTIMATE | OTHER",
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
            {"label": m["source"], "url": m["url"], "as_of": m["as_of"], "tier": m.get("tier", "")}
            for m in stored_members
        ] + [
            {"label": point.label, "url": point.url, "as_of": point.as_of.isoformat(), "tier": point.tier}
            for point in cal.reference_points
        ],
        "dataset": dataset.dataset_metadata(),
        "reference_points": [
            {
                "key": point.key,
                "label": point.label,
                "value": point.value,
                "as_of": point.as_of.isoformat(),
                "publisher": point.publisher,
                "url": point.url,
                "tier": point.tier,
                "note": point.note,
            }
            for point in cal.reference_points
        ],
        "precision_ceiling": (
            "Census-grade precision is impossible until a new enumeration: the 2006 count is "
            "disputed, the 2023 census was postponed, and the best independent check (GRID3 v3.0) "
            "has a 95% interval of ±2.1% before the shared-uncertainty floor is applied."
        ),
    }


# --------------------------------------------------------------------------
# Provenance
# --------------------------------------------------------------------------
def provenance_payload() -> dict:
    """Everything the ticker is built from, with dates, links and caveats."""
    cal = dataset.calibration()
    anchor = anchor_result()
    return {
        "generated_at": cal.generated_at,
        "members": [member.as_dict() for member in anchor.members],
        "reference_points": [
            {
                "key": point.key,
                "label": point.label,
                "value": point.value,
                "as_of": point.as_of.isoformat(),
                "publisher": point.publisher,
                "url": point.url,
                "tier": point.tier,
                "note": point.note,
            }
            for point in cal.reference_points
        ],
        "vital": {
            "year": cal.vital.year,
            "as_of": cal.vital.as_of.isoformat(),
            "births": cal.vital.births,
            "deaths": cal.vital.deaths,
            "net_migration": cal.vital.net_migration,
            "source": cal.vital.source,
            "url": cal.vital.url,
            "license": cal.vital.license,
            "cross_checks": cal.vital.cross_checks,
            "notes": cal.vital.notes,
        },
        "dataset": dataset.dataset_metadata(),
        "caveats": [
            "No Nigerian census has been completed since 2006; the 2023 census was postponed.",
            "The 2006 census total (140,431,790) is itself disputed and is used only as a historical reference.",
            "World Bank and GRID3 national totals are rescaled to UN WPP, so they corroborate rather than independently verify the UN series.",
            "NIMC enrolment counts are administrative: enrolments are not the same as unique issued NINs and coverage is unknown.",
            "State fertility and median-age columns are zone-level model estimates from NDHS 2023-24, not official state statistics.",
            "The published interval describes disagreement between credible sources plus the census gap; it is not a sampling confidence interval.",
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
    ci_low: int | None = None,
    ci_high: int | None = None,
    ci_level: float = 0.95,
    data_vintage: str | None = None,
    weights: dict | None = None,
    ensemble: dict | None = None,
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
        ci_low=ci_low if ci_low is not None else int(round(anchor_population * (1 - confidence_margin))),
        ci_high=ci_high if ci_high is not None else int(round(anchor_population * (1 + confidence_margin))),
        ci_level=ci_level,
        data_vintage=data_vintage or utcnow().date().isoformat(),
        calibration_notes=notes,
        weights_json=json.dumps(weights or {}),
        ensemble_json=json.dumps(ensemble) if ensemble else None,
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
