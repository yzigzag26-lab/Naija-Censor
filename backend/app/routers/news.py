"""Verified demographic news feed (FR-04)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..models import DemographicNewsSignal
from ..schemas import AdminApprovalRequest, NewsItemOut, NewsPage
from ..services import model

router = APIRouter(tags=["news"])


def require_admin(x_admin_token: str | None = Header(default=None)) -> None:
    if not settings.require_admin_token:
        return
    if x_admin_token != settings.admin_token:
        raise HTTPException(status_code=401, detail="Invalid or missing X-Admin-Token")


@router.get("/news/verified", response_model=NewsPage, summary="AI-summarized verified signals")
def verified(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    category: str | None = Query(default=None, description="NIN_TOTAL, BIRTH_REGISTRY, CENSUS, MIGRATION, STATE_ESTIMATE, OTHER"),
    agency: str | None = None,
    db: Session = Depends(get_db),
) -> NewsPage:
    filters = [DemographicNewsSignal.is_verified.is_(True)]
    if category:
        filters.append(func.upper(DemographicNewsSignal.metric_category) == category.upper())
    if agency:
        filters.append(func.lower(DemographicNewsSignal.agency) == agency.lower())

    total = db.scalar(select(func.count()).select_from(DemographicNewsSignal).where(*filters)) or 0
    rows = db.scalars(
        select(DemographicNewsSignal)
        .where(*filters)
        .order_by(DemographicNewsSignal.published_at.desc().nullslast(), DemographicNewsSignal.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return NewsPage(
        total=total,
        page=page,
        page_size=page_size,
        items=[NewsItemOut.model_validate(row, from_attributes=True) for row in rows],
        data_mode=model.data_mode(db),
    )


@router.get("/news/signals", response_model=NewsPage, summary="All signals incl. unverified (transparency)")
def signals(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
) -> NewsPage:
    total = db.scalar(select(func.count()).select_from(DemographicNewsSignal)) or 0
    rows = db.scalars(
        select(DemographicNewsSignal)
        .order_by(DemographicNewsSignal.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return NewsPage(
        total=total,
        page=page,
        page_size=page_size,
        items=[NewsItemOut.model_validate(row, from_attributes=True) for row in rows],
        data_mode=model.data_mode(db),
    )


@router.post(
    "/news/{signal_id}/approve",
    response_model=NewsItemOut,
    dependencies=[Depends(require_admin)],
    summary="Admin approval gate",
)
def approve(signal_id: int, body: AdminApprovalRequest, db: Session = Depends(get_db)) -> NewsItemOut:
    row = db.get(DemographicNewsSignal, signal_id)
    if not row:
        raise HTTPException(status_code=404, detail="Signal not found")
    row.is_verified = True
    row.trust_tier = "admin-approved"
    row.raw_excerpt = (row.raw_excerpt or "") + f"\n\n[approved: {body.reason or 'manual review'}]"
    db.commit()
    db.refresh(row)
    return NewsItemOut.model_validate(row, from_attributes=True)


@router.post(
    "/news/{signal_id}/reject",
    response_model=NewsItemOut,
    dependencies=[Depends(require_admin)],
    summary="Reject a signal",
)
def reject(signal_id: int, body: AdminApprovalRequest, db: Session = Depends(get_db)) -> NewsItemOut:
    row = db.get(DemographicNewsSignal, signal_id)
    if not row:
        raise HTTPException(status_code=404, detail="Signal not found")
    row.is_verified = False
    row.trust_tier = "rejected"
    row.raw_excerpt = (row.raw_excerpt or "") + f"\n\n[rejected: {body.reason or 'manual review'}]"
    db.commit()
    db.refresh(row)
    return NewsItemOut.model_validate(row, from_attributes=True)
