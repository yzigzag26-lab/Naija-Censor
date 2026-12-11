"""Pydantic v2 response contracts (TAD §2.6)."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, PlainSerializer

from .timeutil import iso_ms


IsoDateTime = Annotated[datetime, PlainSerializer(iso_ms, return_type=str)]
IsoDateTimeOpt = Annotated[datetime | None, PlainSerializer(iso_ms, return_type=str | None)]


class VitalFlows(BaseModel):
    births: int
    deaths: int
    net_migration: int
    net_growth: int


class TodayFlows(VitalFlows):
    seconds_elapsed: int


class Milestone(BaseModel):
    target: int
    remaining: int
    reached_at_estimate: str | None


class LivePopulationResponse(BaseModel):
    server_utc: IsoDateTime
    anchor_timestamp: IsoDateTime
    anchor_population: int
    current_population: int = Field(description="Population at server_utc, rounded to an integer")
    confidence_margin: float = Field(description="Half-width of the published interval, e.g. 0.02 for ±2%")
    confidence_band: dict[str, int]
    ci_level: float = 0.95
    data_vintage: str | None = None
    dataset_generated_at: str | None = None
    sources_count: int = 0
    precision: dict = Field(default_factory=dict)

    net_per_second: float
    births_per_second: float
    deaths_per_second: float
    net_migration_per_second: float
    annual_flows: dict[str, int]

    today: TodayFlows
    year_to_date: VitalFlows
    day_bounds_utc: dict[str, str]
    year_bounds_utc: dict[str, str]

    next_milestone: Milestone
    calibration_notes: str | None
    data_mode: Literal["live", "bundled"] = "bundled"
    cached: bool = False
    cache_backend: str = "in-process-ttl"


class StateOut(BaseModel):
    state_code: str
    state_name: str
    capital: str | None
    geopolitical_zone: str
    population_estimate: int
    annual_growth_rate: float
    fertility_rate: float | None
    median_age: float | None
    land_area_km2: float | None
    density_per_km2: float | None
    share_of_national: float
    census_2006_population: int | None
    projection_2022_population: int | None = None
    source_tag: str | None
    growth_source: str | None = None
    net_per_second: float = 0.0
    anchor_timestamp: IsoDateTime | None = None
    live_population: int | None = None
    updated_at: IsoDateTimeOpt = None


class StatesResponse(BaseModel):
    server_utc: IsoDateTime
    national_population: int
    national_live_population: int | None = None
    national_net_per_second: float | None = None
    count: int
    states: list[StateOut]


class ZoneSummary(BaseModel):
    zone: str
    population: int
    share_of_national: float
    states: int
    growth_rate_weighted: float
    net_per_second: float = 0.0
    avg_density: float | None
    avg_median_age: float | None


class NewsItemOut(BaseModel):
    id: int
    headline: str
    source_name: str
    source_url: str
    published_at: IsoDateTimeOpt
    metric_category: str | None
    agency: str | None
    extracted_value: int | None
    ai_summary: str
    credibility_score: float | None
    is_verified: bool
    trust_tier: str | None
    extraction_engine: str | None


class NewsPage(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[NewsItemOut]
    data_mode: Literal["live", "bundled"] = "bundled"


class EnsembleMemberOut(BaseModel):
    key: str
    label: str
    value: int
    weight: float
    contribution: int
    as_of: str
    source: str
    url: str
    method: str
    variance_note: str
    license: str = ""
    tier: str = ""
    raw_value: int | None = None
    sd_relative: float = 0.0
    annual_growth_pct: float = 0.0
    sd: int = 0


class MethodologyResponse(BaseModel):
    formula: str
    velocity_formula: str
    live_formula: str
    weights: dict[str, float]
    members: list[EnsembleMemberOut]
    anchor_population: int
    anchor_timestamp: IsoDateTime
    ci_low: int | None = None
    ci_high: int | None = None
    ci_level: float = 0.95
    weighted_sd: float
    confidence_margin: float
    confidence_method: str
    vital_assumptions: dict
    state_allocation_method: str
    guardrails: list[str]
    verification_policy: str
    ai_extraction_schema: dict
    sync_cadence: dict
    source_links: list[dict]
    dataset: dict = Field(default_factory=dict)
    reference_points: list[dict] = Field(default_factory=list)
    precision_ceiling: str = ""


class SourceStatusOut(BaseModel):
    source_name: str
    status: str
    records_ingested: int
    latency_ms: float | None
    message: str | None
    fetched_at: str


class SyncReport(BaseModel):
    ok: bool
    started_utc: IsoDateTime
    finished_utc: IsoDateTime
    anchor_population: int
    anchor_changed: bool
    guardrail: str
    sources: list[SourceStatusOut]
    news_ingested: int
    notes: list[str]


class ReferencePointOut(BaseModel):
    key: str
    label: str
    value: int
    as_of: str
    publisher: str
    url: str
    tier: str
    note: str


class ProvenanceResponse(BaseModel):
    generated_at: str
    members: list[EnsembleMemberOut]
    reference_points: list[ReferencePointOut]
    vital: dict
    dataset: dict
    caveats: list[str]


class AdminApprovalRequest(BaseModel):
    reason: str | None = None
