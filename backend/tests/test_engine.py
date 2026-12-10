"""Pure engine maths — the highest-value tests in the system."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app import engine
from app.seed_data import ENSEMBLE_SNAPSHOTS, STATE_SEED, VITAL_ANNUAL


def members():
    return engine.build_members(ENSEMBLE_SNAPSHOTS)


def test_weights_sum_to_one_and_anchor_is_weighted_mean():
    anchor = engine.compute_anchor(members())
    expected = sum(m.value * m.weight for m in members())
    assert anchor.population == pytest.approx(expected, abs=1)
    assert anchor.confidence_margin == 0.017


def test_rejects_weights_that_do_not_sum_to_one():
    bad = [dict(ENSEMBLE_SNAPSHOTS[0], weight=0.5), dict(ENSEMBLE_SNAPSHOTS[1], weight=0.2)]
    with pytest.raises(ValueError):
        engine.build_members(bad)


def test_confidence_margin_is_floored_and_capped():
    tight = engine.compute_anchor(
        engine.build_members(
            [
                {"key": "a", "label": "A", "value": 200_000_000, "weight": 0.5, "as_of": "", "source": "", "url": "", "method": "", "variance_note": ""},
                {"key": "b", "label": "B", "value": 200_000_010, "weight": 0.5, "as_of": "", "source": "", "url": "", "method": "", "variance_note": ""},
            ]
        )
    )
    assert tight.confidence_margin == 0.012

    wild = engine.compute_anchor(
        engine.build_members(
            [
                {"key": "a", "label": "A", "value": 100_000_000, "weight": 0.5, "as_of": "", "source": "", "url": "", "method": "", "variance_note": ""},
                {"key": "b", "label": "B", "value": 400_000_000, "weight": 0.5, "as_of": "", "source": "", "url": "", "method": "", "variance_note": ""},
            ]
        )
    )
    assert wild.confidence_margin == 0.03


def test_speed_vector_matches_annual_flows():
    speeds = engine.speed_vector(
        VITAL_ANNUAL["births"], VITAL_ANNUAL["deaths"], VITAL_ANNUAL["net_migration"]
    )
    assert speeds["births_per_second"] == pytest.approx(8_620_000 / 31_536_000)
    net = speeds["births_per_second"] - speeds["deaths_per_second"] + speeds["net_migration_per_second"]
    assert speeds["net_per_second"] == pytest.approx(net)
    assert 0.15 < speeds["net_per_second"] < 0.25


def test_population_advances_linearly_from_anchor():
    anchor_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    later = anchor_at + timedelta(seconds=1_000_000)
    value = engine.population_at(232_000_000, anchor_at, 0.1877, later)
    assert value == pytest.approx(232_000_000 + 187_700, abs=1)

    before = engine.population_at(232_000_000, anchor_at, 0.1877, anchor_at - timedelta(days=1))
    assert before < 232_000_000


def test_day_and_year_stats_are_monotonic_and_bounded():
    now = datetime(2026, 7, 1, 12, 0, tzinfo=timezone.utc)
    rates = engine.speed_vector(8_620_000, 2_665_000, -35_000)
    stats = engine.day_and_year_stats(now, rates)

    assert 0 <= stats["today"]["births"] <= stats["year_to_date"]["births"]
    assert stats["today"]["seconds_elapsed"] == 12 * 3600
    assert stats["today"]["net_growth"] == (
        stats["today"]["births"] - stats["today"]["deaths"] + stats["today"]["net_migration"]
    )
    # 1 July at noon is ~181.5 days into the year → about half of annual births.
    assert 4_200_000 < stats["year_to_date"]["births"] < 4_400_000


def test_state_allocation_sums_exactly_to_anchor():
    rows = [
        {
            "state_code": code,
            "census_2006_population": census,
            "annual_growth_rate": growth,
            "land_area_km2": area,
        }
        for code, _name, _capital, _zone, census, growth, _tfr, _age, area in STATE_SEED
    ]
    anchor = 232_718_100
    allocated = engine.allocate_states(rows, anchor, 2026)

    assert len(allocated) == 37
    assert sum(a["population_estimate"] for a in allocated) == anchor
    assert sum(a["share_of_national"] for a in allocated) == pytest.approx(1.0, abs=1e-4)
    assert all(a["density_per_km2"] and a["density_per_km2"] > 0 for a in allocated)
    # Lagos should be far denser than Taraba.
    by_code = {a["state_code"]: a for a in allocated}
    assert by_code["LA"]["density_per_km2"] > by_code["TA"]["density_per_km2"] * 10


def test_guardrail_blocks_large_drift():
    allowed, reason = engine.guardrail_ok(240_000_000, 232_000_000, 0.05)
    assert allowed is True
    assert "within guardrail" in reason

    blocked, reason = engine.guardrail_ok(260_000_000, 232_000_000, 0.05)
    assert blocked is False
    assert "exceeds" in reason


def test_next_milestone_is_ahead():
    milestone = engine.next_milestone(232_718_100, 0.1877)
    assert milestone["target"] == 233_000_000
    assert 0 < milestone["remaining"] < 1_000_000
    assert milestone["reached_at_estimate"] is not None
