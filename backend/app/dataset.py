"""Calibration dataset loader.

The numbers behind the ticker live in two reviewable JSON files:

``data/calibration.json``  national ensemble members, vital rates, reference points
``data/states.json``       36 states + FCT (2006 census and NPC 2022 projections)

Everything is dated and attributed. `scripts/refresh_calibration.py` can rebuild the
national file from the live UN / World Bank / WorldPop endpoints; when no network is
available the committed vintage stays in force and the UI labels it as such.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
CALIBRATION_PATH = DATA_DIR / "calibration.json"
STATES_PATH = DATA_DIR / "states.json"


@dataclass(frozen=True)
class EnsembleMember:
    key: str
    label: str
    value: int
    as_of: date
    annual_growth: float
    sd_relative: float
    tier: str
    source: str
    url: str
    license: str
    method: str
    variance_note: str


@dataclass(frozen=True)
class ReferencePoint:
    key: str
    label: str
    value: int
    as_of: date
    publisher: str
    url: str
    tier: str
    note: str


@dataclass(frozen=True)
class VitalRates:
    year: int
    as_of: date
    births: int
    deaths: int
    net_migration: int
    source: str
    url: str
    license: str
    cross_checks: list[dict] = field(default_factory=list)
    notes: str = ""


@dataclass(frozen=True)
class StateReference:
    state_code: str
    state_name: str
    capital: str
    geopolitical_zone: str
    land_area_km2: float
    census_2006_population: int
    projection_2022_population: int
    annual_growth_rate_pct: float
    fertility_rate: float
    median_age: float


@dataclass(frozen=True)
class Calibration:
    schema_version: str
    generated_at: str
    shared_uncertainty_floor: float
    census_gap_floor_margin: float
    max_margin: float
    max_single_weight: float
    monte_carlo: dict
    members: tuple[EnsembleMember, ...]
    vital: VitalRates
    reference_points: tuple[ReferencePoint, ...]
    notes: str
    source_meta: dict

    def member(self, key: str) -> EnsembleMember:
        for member in self.members:
            if member.key == key:
                return member
        raise KeyError(key)


def _parse_date(value: str) -> date:
    return date.fromisoformat(value[:10])


def _load_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


@lru_cache(maxsize=1)
def calibration() -> Calibration:
    raw = _load_json(CALIBRATION_PATH)
    members = tuple(
        EnsembleMember(
            key=row["key"],
            label=row["label"],
            value=int(row["value"]),
            as_of=_parse_date(row["as_of"]),
            annual_growth=float(row["annual_growth"]),
            sd_relative=float(row["sd_relative"]),
            tier=row["tier"],
            source=row["source"],
            url=row["url"],
            license=row["license"],
            method=row["method"],
            variance_note=row["variance_note"],
        )
        for row in raw["members"]
    )
    vital = raw["vital"]
    return Calibration(
        schema_version=raw["schema_version"],
        generated_at=raw["generated_at"],
        shared_uncertainty_floor=float(raw["shared_uncertainty_floor"]),
        census_gap_floor_margin=float(raw["census_gap_floor_margin"]),
        max_margin=float(raw["max_margin"]),
        max_single_weight=float(raw["max_single_weight"]),
        monte_carlo=raw["monte_carlo"],
        members=members,
        vital=VitalRates(
            year=int(vital["year"]),
            as_of=_parse_date(vital["as_of"]),
            births=int(vital["births"]),
            deaths=int(vital["deaths"]),
            net_migration=int(vital["net_migration"]),
            source=vital["source"],
            url=vital["url"],
            license=vital["license"],
            cross_checks=list(vital.get("cross_checks", [])),
            notes=vital.get("notes", ""),
        ),
        reference_points=tuple(
            ReferencePoint(
                key=row["key"],
                label=row["label"],
                value=int(row["value"]),
                as_of=_parse_date(row["as_of"]),
                publisher=row["publisher"],
                url=row["url"],
                tier=row["tier"],
                note=row.get("note", ""),
            )
            for row in raw["reference_points"]
        ),
        notes=raw.get("notes", ""),
        source_meta={"path": str(CALIBRATION_PATH), "retrieved_at": raw.get("generated_at")},
    )


@lru_cache(maxsize=1)
def state_references() -> tuple[StateReference, ...]:
    raw = _load_json(STATES_PATH)
    return tuple(
        StateReference(
            state_code=row["state_code"],
            state_name=row["state_name"],
            capital=row["capital"],
            geopolitical_zone=row["geopolitical_zone"],
            land_area_km2=float(row["land_area_km2"]),
            census_2006_population=int(row["census_2006_population"]),
            projection_2022_population=int(row["projection_2022_population"]),
            annual_growth_rate_pct=float(row["annual_growth_rate_pct"]),
            fertility_rate=float(row["fertility_rate"]),
            median_age=float(row["median_age"]),
        )
        for row in raw["states"]
    )


@lru_cache(maxsize=1)
def state_source_meta() -> dict:
    return _load_json(STATES_PATH)["source"]


def dataset_metadata() -> dict:
    cal = calibration()
    return {
        "calibration": {
            "schema_version": cal.schema_version,
            "generated_at": cal.generated_at,
            "path": cal.source_meta["path"],
            "members": len(cal.members),
            "notes": cal.notes,
        },
        "states": {
            "schema_version": _load_json(STATES_PATH)["schema_version"],
            "generated_at": _load_json(STATES_PATH)["generated_at"],
            "count": len(state_references()),
            "source": state_source_meta(),
        },
        "vital": {
            "year": cal.vital.year,
            "as_of": cal.vital.as_of.isoformat(),
            "source": cal.vital.source,
            "url": cal.vital.url,
        },
    }


def reference_point(key: str) -> ReferencePoint | None:
    return next((point for point in calibration().reference_points if point.key == key), None)


def reload_dataset() -> None:
    """Drop cached parses after a refresh writes new files."""
    calibration.cache_clear()
    state_references.cache_clear()
    state_source_meta.cache_clear()


def utc_today() -> date:
    return datetime.now(timezone.utc).date()
