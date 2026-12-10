"""Provenance integrity: every number must be dated, attributed and checkable."""

from __future__ import annotations

import json
from datetime import date

import pytest

from app import dataset


def test_calibration_file_is_parseable_and_versioned():
    raw = json.loads(dataset.CALIBRATION_PATH.read_text())
    assert raw["schema_version"] == "2.0"
    assert raw["generated_at"].startswith("202")
    assert len(raw["members"]) >= 4


def test_every_member_is_dated_attributed_and_licensed():
    cal = dataset.calibration()
    for member in cal.members:
        assert member.value > 100_000_000
        assert member.url.startswith("https://")
        assert member.source
        assert member.method
        assert member.license
        assert member.sd_relative > 0
        assert member.as_of <= date(2026, 12, 31)
        # A projection cannot be asserted for a date before its own vintage.
        assert member.as_of >= date(2020, 1, 1)


def test_vital_flows_are_internally_consistent():
    cal = dataset.calibration()
    vital = cal.vital
    assert vital.year == 2026
    assert vital.births > vital.deaths > 0
    net = vital.births - vital.deaths + vital.net_migration
    assert 4_000_000 < net < 6_000_000
    implied_rate = net / 244_500_000
    assert 0.015 < implied_rate < 0.025
    assert vital.url.startswith("https://")
    assert vital.cross_checks


def test_reference_points_include_the_last_census_and_identity_counts():
    keys = {point.key for point in dataset.calibration().reference_points}
    assert {"census_2006", "npc_2022", "wb_2025", "grid3_2025", "nin_enrolments_2026"} <= keys
    census = dataset.reference_point("census_2006")
    assert census is not None and census.value == 140_431_790
    assert census.as_of == date(2006, 3, 21)


def test_grd3_interval_is_documented_consistently():
    raw = json.loads(dataset.CALIBRATION_PATH.read_text())
    grid3 = next(m for m in raw["members"] if m["key"] == "grid3_worldpop")
    # sd_relative should reproduce the published 95% CI half-width (~2.05%).
    assert 0.008 < grid3["sd_relative"] < 0.013
    assert "233,596,990" in grid3["source"]


def test_states_cover_36_plus_fct_and_census_sums_officially():
    refs = dataset.state_references()
    assert len(refs) == 37
    assert len({ref.state_code for ref in refs}) == 37
    assert sum(ref.census_2006_population for ref in refs) == 140_431_790
    assert {ref.geopolitical_zone for ref in refs} == {
        "North West",
        "North East",
        "North Central",
        "South West",
        "South East",
        "South South",
    }


def test_state_projections_are_not_below_the_census():
    for ref in dataset.state_references():
        assert ref.projection_2022_population > ref.census_2006_population
        assert 0.5 < ref.annual_growth_rate_pct < 6.0
        assert ref.land_area_km2 > 0


def test_state_baseline_sums_to_the_official_projection_within_rounding():
    total = sum(ref.projection_2022_population for ref in dataset.state_references())
    assert total == pytest.approx(216_783_400, abs=25_000)


def test_dataset_metadata_exposes_sources_not_secrets():
    meta = dataset.dataset_metadata()
    assert meta["calibration"]["members"] >= 4
    assert meta["states"]["count"] == 37
    assert "source" in meta["states"]
    assert meta["vital"]["year"] == 2026
    serialized = json.dumps(meta).lower()
    for forbidden in ("token", "password", "api_key", "secret"):
        assert forbidden not in serialized
