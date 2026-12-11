"""Pure engine maths — the highest-value tests in the system."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import pytest

from app import dataset, engine


def synthetic(value: int, sd: float, key: str = "x") -> engine.EnsembleMember:
    return engine.EnsembleMember(
        key=key,
        label=key.upper(),
        value=value,
        weight=0.0,
        as_of="2026-01-01",
        source="test",
        url="https://example.org",
        method="",
        variance_note="",
        sd_relative=sd,
    )


def test_align_value_compounds_growth_and_is_identity_at_as_of():
    assert engine.align_value(200_000_000, 0.025, date(2026, 1, 1), date(2026, 1, 1)) == 200_000_000
    one_year = engine.align_value(200_000_000, 0.025, date(2026, 1, 1), date(2027, 1, 1))
    assert one_year == pytest.approx(205_000_000, rel=0.0012)  # 365/365.2425 days
    backwards = engine.align_value(200_000_000, 0.025, date(2026, 1, 1), date(2025, 1, 1))
    assert backwards < 200_000_000


def test_combine_ensemble_is_inverse_variance_weighted_mean():
    members = [synthetic(240_000_000, 0.02, "a"), synthetic(250_000_000, 0.04, "b")]
    result = engine.combine_ensemble(members, shared_floor=0.0, max_single_weight=1.0, draws=2000)

    sigma_a = 240_000_000 * 0.02
    sigma_b = 250_000_000 * 0.04
    w_a = (1 / sigma_a**2) / (1 / sigma_a**2 + 1 / sigma_b**2)
    w_b = 1 - w_a
    expected = 240_000_000 * w_a + 250_000_000 * w_b

    assert result.population == pytest.approx(expected, abs=2)
    assert sum(m.weight for m in result.members) == pytest.approx(1.0)
    assert result.weighted_mean == pytest.approx(expected, abs=2)
    assert result.ci_low < result.population < result.ci_high


def test_single_weight_cap_is_enforced():
    members = [
        synthetic(240_000_000, 0.001, "precise"),
        synthetic(250_000_000, 0.20, "loose-a"),
        synthetic(248_000_000, 0.20, "loose-b"),
    ]
    result = engine.combine_ensemble(members, shared_floor=0.0, max_single_weight=0.45, draws=2000)
    weights = {m.key: m.weight for m in result.members}
    assert max(weights.values()) <= 0.45 + 1e-9
    assert sum(weights.values()) == pytest.approx(1.0)
    # The precise source is capped; the remainder is shared by the two loose ones.
    assert weights["loose-a"] == pytest.approx(weights["loose-b"], abs=0.01)
    # An infeasible cap is relaxed to 1/n rather than failing.
    pair = engine.combine_ensemble(members[:2], shared_floor=0.0, max_single_weight=0.45, draws=500)
    assert max(m.weight for m in pair.members) == pytest.approx(0.5)


def test_interval_is_floored_by_the_census_gap():
    members = [synthetic(240_000_000, 0.0005, "a"), synthetic(240_000_010, 0.0005, "b")]
    result = engine.combine_ensemble(
        members, shared_floor=0.0, max_single_weight=1.0, census_floor=0.02, draws=2000
    )
    assert result.confidence_margin == pytest.approx(0.02)
    assert result.method["applied_floor"] == "census_gap"
    assert result.ci_low == pytest.approx(result.population * 0.98, abs=1)


def test_interval_is_capped_when_sources_disagree_wildly():
    members = [synthetic(100_000_000, 0.30, "a"), synthetic(400_000_000, 0.30, "b")]
    result = engine.combine_ensemble(
        members, shared_floor=0.02, max_single_weight=1.0, max_margin=0.04, draws=2000
    )
    assert result.confidence_margin == pytest.approx(0.04)


def test_monte_carlo_is_deterministic_for_a_fixed_seed():
    members = [synthetic(244_000_000, 0.02, "a"), synthetic(245_000_000, 0.03, "b")]
    first = engine.combine_ensemble(members, draws=2000, seed=7)
    second = engine.combine_ensemble(members, draws=2000, seed=7)
    assert (first.ci_low, first.ci_high, first.population) == (second.ci_low, second.ci_high, second.population)


def test_real_dataset_produces_a_plausible_2026_anchor():
    cal = dataset.calibration()
    members = engine.members_from_dataset(cal.members, date(2026, 12, 10))
    result = engine.combine_ensemble(
        members,
        shared_floor=cal.shared_uncertainty_floor,
        max_single_weight=cal.max_single_weight,
        census_floor=cal.census_gap_floor_margin,
        max_margin=cal.max_margin,
    )
    assert 235_000_000 < result.population < 255_000_000
    assert result.ci_low < result.population < result.ci_high
    assert 0.015 <= result.confidence_margin <= 0.04
    assert len(result.members) == len(cal.members)
    assert sum(m.weight for m in result.members) == pytest.approx(1.0)
    # Every member is dated and attributable.
    assert all(m.as_of for m in result.members)
    assert all(m.url.startswith("https://") for m in result.members)


def test_vital_velocity_matches_un_wpp_2026_flows():
    cal = dataset.calibration()
    speeds = engine.speed_vector(cal.vital.births, cal.vital.deaths, cal.vital.net_migration)
    assert speeds["births_per_second"] == pytest.approx(cal.vital.births / 31_536_000)
    net = speeds["births_per_second"] - speeds["deaths_per_second"] + speeds["net_migration_per_second"]
    assert speeds["net_per_second"] == pytest.approx(net)
    assert 0.14 < speeds["net_per_second"] < 0.18


def test_growth_consistency_flags_anchor_flow_mismatch():
    check = engine.growth_consistency(244_544_156, 7_711_752, 2_780_783, -2_810)
    assert check["vital_growth_per_year"] == 4_928_159
    assert 0.019 <= check["vital_growth_rate"] <= 0.021


def test_population_advances_linearly_from_anchor():
    anchor_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    later = anchor_at + timedelta(seconds=1_000_000)
    value = engine.population_at(244_000_000, anchor_at, 0.1563, later)
    assert value == pytest.approx(244_000_000 + 156_300, abs=1)

    before = engine.population_at(244_000_000, anchor_at, 0.1563, anchor_at - timedelta(days=1))
    assert before < 244_000_000


def test_day_and_year_stats_are_monotonic_and_bounded():
    now = datetime(2026, 7, 1, 12, 0, tzinfo=timezone.utc)
    rates = engine.speed_vector(7_711_752, 2_780_783, -2_810)
    stats = engine.day_and_year_stats(now, rates)

    assert 0 <= stats["today"]["births"] <= stats["year_to_date"]["births"]
    assert stats["today"]["seconds_elapsed"] == 12 * 3600
    assert stats["today"]["net_growth"] == (
        stats["today"]["births"] - stats["today"]["deaths"] + stats["today"]["net_migration"]
    )
    # 1 July at noon is ~181.5 days into the year → about half of annual births.
    assert 3_800_000 < stats["year_to_date"]["births"] < 3_900_000


def test_state_allocation_sums_exactly_to_anchor():
    rows = [
        {
            "state_code": ref.state_code,
            "census_2006_population": ref.census_2006_population,
            "projection_2022_population": ref.projection_2022_population,
            "land_area_km2": ref.land_area_km2,
        }
        for ref in dataset.state_references()
    ]
    anchor = 244_544_156
    allocated = engine.allocate_states(rows, anchor, date(2026, 12, 10))

    assert len(allocated) == 37
    assert sum(a["population_estimate"] for a in allocated) == anchor
    assert sum(a["share_of_national"] for a in allocated) == pytest.approx(1.0, abs=1e-4)
    assert all(a["density_per_km2"] and a["density_per_km2"] > 0 for a in allocated)
    by_code = {a["state_code"]: a for a in allocated}
    assert by_code["LA"]["density_per_km2"] > by_code["TA"]["density_per_km2"] * 10
    # Kano and Lagos lead on absolute population; both exceed 15 million.
    assert by_code["KN"]["population_estimate"] > 15_000_000
    assert by_code["LA"]["population_estimate"] > 15_000_000


def test_state_velocities_sum_to_the_national_velocity():
    rows = [
        {
            "state_code": ref.state_code,
            "population_estimate": 6_000_000,
            "annual_growth_rate": ref.annual_growth_rate_pct,
        }
        for ref in dataset.state_references()
    ]
    national = 0.15627089675291725
    velocities = engine.state_velocity(rows, national)

    assert len(velocities) == 37
    assert sum(velocities.values()) == pytest.approx(national, rel=1e-12)
    assert all(value > 0 for value in velocities.values())
    # Differential growth survives the rescale: faster-growing states move faster.
    fastest = max(rows, key=lambda row: row["annual_growth_rate"])
    slowest = min(rows, key=lambda row: row["annual_growth_rate"])
    assert velocities[fastest["state_code"]] > velocities[slowest["state_code"]]


def test_state_velocity_falls_back_to_population_share():
    rows = [
        {"state_code": "A", "population_estimate": 100, "annual_growth_rate": 0.0},
        {"state_code": "B", "population_estimate": 300, "annual_growth_rate": 0.0},
    ]
    velocities = engine.state_velocity(rows, 0.4)
    assert velocities["A"] == pytest.approx(0.1)
    assert velocities["B"] == pytest.approx(0.3)


def test_guardrail_blocks_large_drift():
    allowed, reason = engine.guardrail_ok(250_000_000, 244_000_000, 0.05)
    assert allowed is True
    assert "within guardrail" in reason

    blocked, reason = engine.guardrail_ok(270_000_000, 244_000_000, 0.05)
    assert blocked is False
    assert "exceeds" in reason


def test_next_milestone_is_ahead_and_deterministic():
    now = datetime(2026, 12, 10, tzinfo=timezone.utc)
    milestone = engine.next_milestone(244_544_156, 0.1563, now=now)
    assert milestone["target"] == 245_000_000
    assert milestone["remaining"] == 455_844
    assert milestone["reached_at_estimate"].endswith("Z")


def test_annual_growth_rate_round_trips():
    growth = engine.annual_growth_rate(9_401_288, 15_462_200, 16.0)
    assert growth == pytest.approx((15_462_200 / 9_401_288) ** (1 / 16) - 1)
    with pytest.raises(ValueError):
        engine.annual_growth_rate(0, 1, 16)
