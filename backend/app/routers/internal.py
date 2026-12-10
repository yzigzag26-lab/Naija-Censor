"""Protected operational endpoints + health."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import cache, get_db
from ..models import CalibrationAudit
from ..schemas import SourceStatusOut, SyncReport
from ..timeutil import iso_ms
from .. import __version__, dataset, engine
from ..services import model, news, sources
from .news import require_admin

router = APIRouter(tags=["internal"])


@router.get("/health", summary="Liveness + effective configuration")
def health(db: Session = Depends(get_db)) -> dict:
    params = model.get_active_params(db)
    return {
        "status": "ok",
        "server_utc": iso_ms(datetime.now(timezone.utc)),
        "environment": settings.environment,
        "database": "postgresql" if not settings.is_sqlite else "sqlite",
        "cache": cache.backend,
        "ai_engine": "gemini-2.5-flash" if settings.gemini_api_key else "heuristic-fallback",
        "anchor_population": params.anchor_population,
        "confidence_margin": params.confidence_margin,
        "ci_low": params.ci_low,
        "ci_high": params.ci_high,
        "data_vintage": params.data_vintage,
        "dataset_sources": len(dataset.calibration().members),
        "version": __version__,
    }


@router.get("/sources/status", response_model=list[SourceStatusOut], summary="Last ETL attempt per source")
def source_status(db: Session = Depends(get_db)) -> list[SourceStatusOut]:
    return [SourceStatusOut(**row) for row in sources.latest_status(db)]


@router.post(
    "/internal/sync",
    response_model=SyncReport,
    dependencies=[Depends(require_admin)],
    summary="Run UN/World Bank/HDX sync + Gemini news extraction",
)
def sync(db: Session = Depends(get_db)) -> SyncReport:
    report = sources.run_full_sync(db, actor="api:sync")
    return SyncReport(**report)


@router.post(
    "/internal/ingest-news",
    dependencies=[Depends(require_admin)],
    summary="Run only the news ingestion pipeline",
)
def ingest_news(db: Session = Depends(get_db)) -> dict:
    return news.ingest_news(db)


@router.get("/internal/calibration-history", summary="Audit trail of ticker calibrations")
def calibration_history(db: Session = Depends(get_db), limit: int = 20) -> list[dict]:
    rows = db.scalars(
        select(CalibrationAudit).order_by(CalibrationAudit.created_at.desc()).limit(min(limit, 100))
    ).all()
    return [
        {
            "id": row.id,
            "previous_anchor": row.previous_anchor,
            "new_anchor": row.new_anchor,
            "delta": (row.new_anchor - row.previous_anchor)
            if row.new_anchor and row.previous_anchor
            else None,
            "actor": row.actor,
            "reason": row.reason,
            "created_at": iso_ms(row.created_at),
        }
        for row in rows
    ]


@router.post(
    "/internal/recalibrate",
    dependencies=[Depends(require_admin)],
    summary="Force a recalibration from the current ensemble (admin)",
)
def recalibrate(db: Session = Depends(get_db)) -> dict:
    cal = dataset.calibration()
    anchor = model.anchor_result()
    speeds = engine.speed_vector(cal.vital.births, cal.vital.deaths, cal.vital.net_migration)
    row = model.apply_calibration(
        db,
        anchor_population=anchor.population,
        births_per_second=speeds["births_per_second"],
        deaths_per_second=speeds["deaths_per_second"],
        net_migration_per_second=speeds["net_migration_per_second"],
        confidence_margin=anchor.confidence_margin,
        ci_low=anchor.ci_low,
        ci_high=anchor.ci_high,
        ci_level=anchor.ci_level,
        data_vintage=cal.generated_at[:10],
        weights={m.key: m.weight for m in anchor.members},
        ensemble=json.loads(model.ensemble_json(anchor, cal)),
        notes="Manual recalibration from the dated calibration dataset",
        actor="api:recalibrate",
    )
    return {
        "ok": True,
        "anchor_population": row.anchor_population,
        "confidence_margin": row.confidence_margin,
        "ci_low": row.ci_low,
        "ci_high": row.ci_high,
    }
