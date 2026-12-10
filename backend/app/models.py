"""SQLAlchemy models — mirrors the PostgreSQL schema in TAD §2.5."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Double,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ModelParameters(Base):
    """Active calibration row (single active row, cached in Redis)."""

    __tablename__ = "model_parameters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    anchor_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    anchor_population: Mapped[int] = mapped_column(BigInteger, nullable=False)
    births_per_second: Mapped[float] = mapped_column(Double, nullable=False)
    deaths_per_second: Mapped[float] = mapped_column(Double, nullable=False)
    net_migration_per_second: Mapped[float] = mapped_column(Double, nullable=False)
    confidence_margin: Mapped[float] = mapped_column(Double, default=0.02)
    ci_low: Mapped[int | None] = mapped_column(BigInteger)
    ci_high: Mapped[int | None] = mapped_column(BigInteger)
    ci_level: Mapped[float] = mapped_column(Double, default=0.95)
    data_vintage: Mapped[str | None] = mapped_column(String(40))
    calibration_notes: Mapped[str | None] = mapped_column(Text)
    weights_json: Mapped[str | None] = mapped_column(Text)
    ensemble_json: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class StateDemographics(Base):
    __tablename__ = "state_demographics"

    state_code: Mapped[str] = mapped_column(String(10), primary_key=True)
    state_name: Mapped[str] = mapped_column(String(100), nullable=False)
    geopolitical_zone: Mapped[str] = mapped_column(String(50), nullable=False)
    population_estimate: Mapped[int] = mapped_column(BigInteger, nullable=False)
    annual_growth_rate: Mapped[float] = mapped_column(Double, nullable=False)
    fertility_rate: Mapped[float | None] = mapped_column(Double)
    median_age: Mapped[float | None] = mapped_column(Double)
    land_area_km2: Mapped[float | None] = mapped_column(Double)
    census_2006_population: Mapped[int | None] = mapped_column(BigInteger)
    projection_2022_population: Mapped[int | None] = mapped_column(BigInteger)
    capital: Mapped[str | None] = mapped_column(String(100))
    source_tag: Mapped[str | None] = mapped_column(String(160))
    growth_source: Mapped[str | None] = mapped_column(String(160))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class DemographicNewsSignal(Base):
    __tablename__ = "demographic_news_signals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    headline: Mapped[str] = mapped_column(Text, nullable=False)
    source_name: Mapped[str] = mapped_column(String(150), nullable=False)
    source_url: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    metric_category: Mapped[str | None] = mapped_column(String(50))
    agency: Mapped[str | None] = mapped_column(String(100))
    extracted_value: Mapped[int | None] = mapped_column(BigInteger)
    ai_summary: Mapped[str] = mapped_column(Text, nullable=False)
    credibility_score: Mapped[float | None] = mapped_column(Double)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    trust_tier: Mapped[str | None] = mapped_column(String(30))
    extraction_engine: Mapped[str | None] = mapped_column(String(40))
    raw_excerpt: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class DataSourceSync(Base):
    """Audit log for every ETL attempt (live, cached or fallback)."""

    __tablename__ = "data_source_syncs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_name: Mapped[str] = mapped_column(String(80), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)  # ok | fallback | error
    records_ingested: Mapped[int] = mapped_column(Integer, default=0)
    payload_json: Mapped[str | None] = mapped_column(Text)
    message: Mapped[str | None] = mapped_column(Text)
    latency_ms: Mapped[float | None] = mapped_column(Float)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CalibrationAudit(Base):
    """Immutable trail of every change to the active ticker parameters."""

    __tablename__ = "calibration_audit"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    model_parameters_id: Mapped[int | None] = mapped_column(
        ForeignKey("model_parameters.id", ondelete="SET NULL")
    )
    previous_anchor: Mapped[int | None] = mapped_column(BigInteger)
    new_anchor: Mapped[int | None] = mapped_column(BigInteger)
    actor: Mapped[str] = mapped_column(String(80), default="system")
    reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
