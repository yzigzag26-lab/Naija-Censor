"""Idempotent first-boot seeding, driven by the dated calibration dataset."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import dataset, engine
from .db import SessionLocal, init_db
from .models import ModelParameters, StateDemographics
from .services import model as model_service
from .services import news, sources

log = logging.getLogger("naija.seed")


def seed_model(db: Session) -> ModelParameters:
    existing = db.scalars(
        select(ModelParameters).where(ModelParameters.is_active.is_(True)).order_by(ModelParameters.id.desc())
    ).first()
    if existing:
        return existing

    cal = dataset.calibration()
    now = datetime.now(timezone.utc)
    anchor = model_service.ensemble_at(now.date())
    speeds = engine.speed_vector(cal.vital.births, cal.vital.deaths, cal.vital.net_migration)

    row = ModelParameters(
        anchor_timestamp=now,
        anchor_population=anchor.population,
        births_per_second=speeds["births_per_second"],
        deaths_per_second=speeds["deaths_per_second"],
        net_migration_per_second=speeds["net_migration_per_second"],
        confidence_margin=anchor.confidence_margin,
        ci_low=anchor.ci_low,
        ci_high=anchor.ci_high,
        ci_level=anchor.ci_level,
        data_vintage=cal.generated_at[:10],
        calibration_notes=model_service.calibration_note(anchor, cal),
        weights_json=model_service.weights_json(anchor),
        ensemble_json=model_service.ensemble_json(anchor, cal),
        is_active=True,
    )
    db.add(row)
    db.commit()
    log.info("seeded model parameters: anchor=%s (±%.2f%%)", f"{row.anchor_population:,}", anchor.confidence_margin * 100)
    return row


def seed_states(db: Session, national_population: int) -> int:
    if db.scalars(select(StateDemographics).limit(1)).first():
        return 0

    now = datetime.now(timezone.utc)
    rows = [
        {
            "state_code": ref.state_code,
            "state_name": ref.state_name,
            "capital": ref.capital,
            "geopolitical_zone": ref.geopolitical_zone,
            "census_2006_population": ref.census_2006_population,
            "projection_2022_population": ref.projection_2022_population,
            "annual_growth_rate": ref.annual_growth_rate_pct,
            "fertility_rate": ref.fertility_rate,
            "median_age": ref.median_age,
            "land_area_km2": ref.land_area_km2,
        }
        for ref in dataset.state_references()
    ]
    growth_source = "NPC/NBS 2022 projection vs 2006 census (compound, 16y)"
    for alloc in engine.allocate_states(rows, national_population, now.date()):
        db.add(
            StateDemographics(
                state_code=alloc["state_code"],
                state_name=alloc["state_name"],
                capital=alloc["capital"],
                geopolitical_zone=alloc["geopolitical_zone"],
                population_estimate=alloc["population_estimate"],
                annual_growth_rate=alloc["annual_growth_rate"],
                fertility_rate=alloc["fertility_rate"],
                median_age=alloc["median_age"],
                land_area_km2=alloc["land_area_km2"],
                census_2006_population=alloc["census_2006_population"],
                projection_2022_population=alloc["projection_2022_population"],
                source_tag="NPC/NBS 2022 projection advanced to today, scaled to national ensemble",
                growth_source=growth_source,
            )
        )
    db.commit()
    log.info("seeded %d states (sum matched to anchor)", len(rows))
    return len(rows)


def bootstrap() -> None:
    init_db()
    with SessionLocal() as db:
        params = seed_model(db)
        seed_states(db, params.anchor_population)
        news.seed_fixtures(db)
        sources.ensure_baseline_sync_rows(db)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    bootstrap()
    print("database bootstrapped")
