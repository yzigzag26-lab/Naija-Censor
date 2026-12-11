"""Population endpoints: live ticker, states, zones, methodology."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import engine
from ..db import get_db
from ..schemas import (
    LivePopulationResponse,
    MethodologyResponse,
    ProvenanceResponse,
    StatesResponse,
    ZoneSummary,
)
from ..services import model

router = APIRouter(tags=["population"])


@router.get("/population/live", response_model=LivePopulationResponse, summary="Synchronized live population")
def live(db: Session = Depends(get_db)) -> LivePopulationResponse:
    return LivePopulationResponse(**model.live_payload(db))


@router.get("/population/states", response_model=StatesResponse, summary="36 states + FCT")
def states(
    zone: str | None = Query(default=None, description="Filter by geopolitical zone, e.g. 'South West'"),
    sort: str | None = Query(
        default="-population_estimate",
        description="Sort key; prefix with '-' for descending. population|growth|density|name|fertility|median_age|share",
    ),
    db: Session = Depends(get_db),
) -> StatesResponse:
    rows = model.states_query(db, zone=zone, sort=sort)
    params = model.get_active_params(db)
    rates = model.active_rates(params)
    now = datetime.now(timezone.utc)
    elapsed = (now - engine.ensure_utc(params.anchor_timestamp)).total_seconds()
    return StatesResponse(
        server_utc=now,
        national_population=params.anchor_population,
        national_live_population=int(
            round(params.anchor_population + elapsed * rates["net_per_second"])
        ),
        national_net_per_second=rates["net_per_second"],
        count=len(rows),
        states=rows,
    )


@router.get("/population/states/{state_code}", summary="Single state profile")
def state_detail(state_code: str, db: Session = Depends(get_db)) -> dict:
    rows = model.states_query(db, sort="-population_estimate")
    hit = next((s for s in rows if s["state_code"].lower() == state_code.lower()), None)
    if not hit:
        raise HTTPException(status_code=404, detail=f"Unknown state code '{state_code}'")
    return hit


@router.get("/population/zones", response_model=list[ZoneSummary], summary="Geopolitical zone rollup")
def zones(db: Session = Depends(get_db)) -> list[ZoneSummary]:
    return [ZoneSummary(**zone) for zone in model.zones_payload(db)]


@router.get(
    "/data/provenance",
    response_model=ProvenanceResponse,
    summary="Dated provenance for every input behind the ticker",
)
def provenance() -> ProvenanceResponse:
    return ProvenanceResponse(**model.provenance_payload())


@router.get("/methodology", response_model=MethodologyResponse, summary="Weights, formulas, sources, guardrails")
def methodology(db: Session = Depends(get_db)) -> MethodologyResponse:
    return MethodologyResponse(**model.methodology_payload(db))
