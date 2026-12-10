"""Idempotent first-boot seeding."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import engine
from .db import SessionLocal, init_db
from .models import ModelParameters, StateDemographics
from .seed_data import ENSEMBLE_SNAPSHOTS, STATE_SEED, VITAL_ANNUAL
from .services import news, sources

log = logging.getLogger("naija.seed")


def seed_model(db: Session) -> ModelParameters:
    existing = db.scalars(
        select(ModelParameters).where(ModelParameters.is_active.is_(True)).order_by(ModelParameters.id.desc())
    ).first()
    if existing:
        return existing

    anchor = engine.compute_anchor(engine.build_members(ENSEMBLE_SNAPSHOTS))
    speeds = engine.speed_vector(
        VITAL_ANNUAL["births"], VITAL_ANNUAL["deaths"], VITAL_ANNUAL["net_migration"]
    )
    row = ModelParameters(
        anchor_timestamp=datetime.now(timezone.utc),
        anchor_population=anchor.population,
        births_per_second=speeds["births_per_second"],
        deaths_per_second=speeds["deaths_per_second"],
        net_migration_per_second=speeds["net_migration_per_second"],
        confidence_margin=anchor.confidence_margin,
        calibration_notes=(
            "Boot calibration: weighted ensemble of GRID3/WorldPop, UN WPP, NPC/NIMC/NBS "
            f"administrative floor and IOM migration adjustment. Ensemble SD {anchor.weighted_sd:,.0f}."
        ),
        is_active=True,
    )
    db.add(row)
    db.commit()
    log.info("seeded model parameters: anchor=%s", f"{row.anchor_population:,}")
    return row


def seed_states(db: Session, national_population: int) -> int:
    if db.scalars(select(StateDemographics).limit(1)).first():
        return 0

    reference_year = datetime.now(timezone.utc).year
    rows = [
        {
            "state_code": code,
            "state_name": name,
            "capital": capital,
            "geopolitical_zone": zone,
            "census_2006_population": census,
            "annual_growth_rate": growth,
            "fertility_rate": tfr,
            "median_age": median_age,
            "land_area_km2": area,
        }
        for code, name, capital, zone, census, growth, tfr, median_age, area in STATE_SEED
    ]
    for alloc in engine.allocate_states(rows, national_population, reference_year):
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
                source_tag=alloc["source_tag"],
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
