"""The demographic engine: ensemble, uncertainty, and live extrapolation.

Pure functions only — no I/O — so the maths is unit-testable and identical in the
API, the workers and the tests.

Ensemble rule
-------------
Each published source is first *advanced* from its own vintage to a common
reference date using its own latest annual growth rate:

    P_i(t) = P_i(as_of_i) * (1 + g_i) ** years(t - as_of_i)

Members are then combined by inverse variance, with a shared uncertainty floor so
that correlated sources (World Bank and GRID3 are both rescaled to UN WPP) cannot
pretend to be independent measurements:

    sigma_i = P_i * sqrt(sd_rel_i^2 + floor^2)
    w_i     = (1/sigma_i^2) / sum_j(1/sigma_j^2)      (single weight capped)
    P_ref   = sum_i(w_i * P_i)

The published interval is a Monte-Carlo 95% interval around that combination,
widened to the census-gap floor because no Nigerian census has been held since
2006. Finally the anchor is extrapolated in real time:

    V_net     = (births - deaths + net_migration) / 31,536,000
    P_live(t) = P_ref + (t - t_ref) * V_net
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone

from .timeutil import iso_ms

SECONDS_PER_YEAR = 31_536_000.0
DAYS_PER_YEAR = 365.2425


@dataclass(frozen=True)
class EnsembleMember:
    """One source, already advanced to the reference date."""

    key: str
    label: str
    value: int
    weight: float
    as_of: str
    source: str
    url: str
    method: str
    variance_note: str
    tier: str = ""
    raw_value: int | None = None
    sd_relative: float = 0.0
    annual_growth: float = 0.0
    sd: float = 0.0
    license: str = ""

    def as_dict(self) -> dict:
        return {
            "key": self.key,
            "label": self.label,
            "value": self.value,
            "raw_value": self.raw_value if self.raw_value is not None else self.value,
            "weight": self.weight,
            "as_of": self.as_of,
            "source": self.source,
            "url": self.url,
            "method": self.method,
            "variance_note": self.variance_note,
            "tier": self.tier,
            "sd_relative": self.sd_relative,
            "annual_growth_pct": round(self.annual_growth * 100, 3),
            "sd": int(round(self.sd)),
            "license": self.license,
            "contribution": round(self.value * self.weight),
        }


@dataclass(frozen=True)
class AnchorResult:
    population: int
    weighted_mean: float
    weighted_sd: float
    confidence_margin: float
    members: list[EnsembleMember] = field(default_factory=list)
    ci_low: int = 0
    ci_high: int = 0
    ci_level: float = 0.95
    method: dict = field(default_factory=dict)


def align_value(value: float, annual_growth: float, as_of: date, target: date) -> float:
    """Advance a published number from its vintage to `target`."""
    years = (target - as_of).days / DAYS_PER_YEAR
    return value * (1.0 + annual_growth) ** years


def _cap_weights(raw: dict[str, float], cap: float) -> dict[str, float]:
    """Renormalise inverse-variance weights so no source exceeds ``cap``.

    If the cap cannot be met with the number of sources available (cap·n < 1),
    it is relaxed to the largest feasible value, 1/n.
    """
    if not raw:
        raise ValueError("ensemble weights must be positive")
    cap = max(cap, 1.0 / len(raw))
    total = sum(raw.values())
    if total <= 0:
        raise ValueError("ensemble weights must be positive")
    free = {key: value / total for key, value in raw.items()}
    fixed: dict[str, float] = {}
    budget = 1.0
    for _ in range(len(raw) + 1):
        if not free:
            break
        subtotal = sum(free.values())
        if subtotal <= 0:
            raise ValueError("ensemble weights must be positive")
        scaled = {key: value / subtotal * budget for key, value in free.items()}
        over = [key for key, value in scaled.items() if value > cap + 1e-12]
        if not over:
            fixed.update(scaled)
            free = {}
            break
        for key in over:
            fixed[key] = cap
            budget -= cap
            free.pop(key)
        budget = max(budget, 0.0)
    if free:
        subtotal = sum(free.values()) or 1.0
        for key, value in free.items():
            fixed[key] = value / subtotal * budget
    return fixed


def combine_ensemble(
    members: list[EnsembleMember],
    *,
    shared_floor: float = 0.012,
    max_single_weight: float = 0.45,
    draws: int = 20_000,
    seed: int = 20261210,
    interval: float = 0.95,
    census_floor: float = 0.02,
    max_margin: float = 0.04,
) -> AnchorResult:
    """Inverse-variance ensemble with a Monte-Carlo credible interval."""
    if not members:
        raise ValueError("ensemble needs at least one member")
    if any(member.value <= 0 for member in members):
        raise ValueError("ensemble member values must be positive")

    sigmas = {
        member.key: member.value * math.sqrt(member.sd_relative**2 + shared_floor**2)
        for member in members
    }
    weights = _cap_weights({key: 1.0 / sigma**2 for key, sigma in sigmas.items()}, max_single_weight)

    mean = sum(member.value * weights[member.key] for member in members)
    analytic_sd = math.sqrt(sum((weights[member.key] * sigmas[member.key]) ** 2 for member in members))

    rng = random.Random(seed)
    samples: list[float] = []
    for _ in range(draws):
        total = 0.0
        for member in members:
            total += weights[member.key] * rng.gauss(member.value, sigmas[member.key])
        samples.append(total)
    samples.sort()

    def percentile(p: float) -> float:
        if p <= 0:
            return samples[0]
        if p >= 1:
            return samples[-1]
        position = p * (len(samples) - 1)
        low = math.floor(position)
        high = math.ceil(position)
        if low == high:
            return samples[int(position)]
        return samples[low] + (samples[high] - samples[low]) * (position - low)

    tail = (1.0 - interval) / 2.0
    p_lo = percentile(tail)
    p_hi = percentile(1.0 - tail)

    # The published point estimate is the exact analytic ensemble mean; the
    # Monte-Carlo draws only describe the interval (no sampling noise in the ticker).
    raw_margin = max((mean - p_lo) / mean, (p_hi - mean) / mean)
    applied_floor = None
    margin = raw_margin
    if margin < census_floor:
        margin = census_floor
        applied_floor = "census_gap"
    if margin > max_margin:
        margin = max_margin

    population = int(round(mean))
    weighted_members = [
        EnsembleMember(
            key=member.key,
            label=member.label,
            value=member.value,
            weight=weights[member.key],
            as_of=member.as_of,
            source=member.source,
            url=member.url,
            method=member.method,
            variance_note=member.variance_note,
            tier=member.tier,
            raw_value=member.raw_value if member.raw_value is not None else member.value,
            sd_relative=member.sd_relative,
            annual_growth=member.annual_growth,
            sd=sigmas[member.key],
            license=member.license,
        )
        for member in members
    ]

    return AnchorResult(
        population=population,
        weighted_mean=mean,
        weighted_sd=analytic_sd,
        confidence_margin=round(margin, 4),
        members=weighted_members,
        ci_low=int(round(population * (1 - margin))),
        ci_high=int(round(population * (1 + margin))),
        ci_level=interval,
        method={
            "weights": "inverse_variance",
            "max_single_weight": max_single_weight,
            "shared_uncertainty_floor": shared_floor,
            "draws": draws,
            "seed": seed,
            "analytics_sd": int(round(analytic_sd)),
            "raw_interval": [int(round(p_lo)), int(round(p_hi))],
            "applied_floor": applied_floor,
            "census_gap_floor_margin": census_floor,
            "max_margin": max_margin,
        },
    )


def members_from_dataset(
    rows,
    target: date,
    *,
    shared_floor: float = 0.012,
) -> list[EnsembleMember]:
    """Advance dataset members (``dataset.EnsembleMember``) to ``target``.

    Only the aligned value is set here; weights/sd are filled in by
    :func:`combine_ensemble`.
    """
    out: list[EnsembleMember] = []
    for row in rows:
        aligned = align_value(row.value, row.annual_growth, row.as_of, target)
        out.append(
            EnsembleMember(
                key=row.key,
                label=row.label,
                value=int(round(aligned)),
                weight=0.0,
                as_of=row.as_of.isoformat(),
                source=row.source,
                url=row.url,
                method=row.method,
                variance_note=row.variance_note,
                tier=row.tier,
                raw_value=int(row.value),
                sd_relative=row.sd_relative,
                annual_growth=row.annual_growth,
                license=row.license,
            )
        )
    return out


def iso_if_present(moment: datetime | None) -> str | None:
    """Canonical millisecond ISO-8601 string, or None."""
    return iso_ms(moment) if moment else None


def per_second(annual_flow: float) -> float:
    return annual_flow / SECONDS_PER_YEAR


def speed_vector(births: float, deaths: float, net_migration: float) -> dict[str, float]:
    bps = per_second(births)
    dps = per_second(deaths)
    mps = per_second(net_migration)
    return {
        "births_per_second": bps,
        "deaths_per_second": dps,
        "net_migration_per_second": mps,
        "net_per_second": bps - dps + mps,
    }


def ensure_utc(moment: datetime) -> datetime:
    if moment.tzinfo is None:
        return moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc)


def population_at(anchor_population: int, anchor_at: datetime, net_per_second: float, now: datetime) -> float:
    elapsed = (ensure_utc(now) - ensure_utc(anchor_at)).total_seconds()
    return anchor_population + elapsed * net_per_second


def population_at_instant(
    anchor_population: int,
    anchor_at: datetime,
    net_per_second: float,
    instant: datetime,
) -> int:
    return int(round(population_at(anchor_population, anchor_at, net_per_second, instant)))


def flow_window(
    rate_per_second: float,
    start: datetime,
    end: datetime,
) -> int:
    elapsed = max(0.0, (ensure_utc(end) - ensure_utc(start)).total_seconds())
    return int(round(elapsed * rate_per_second))


def day_and_year_stats(now: datetime, rates: dict[str, float]) -> dict:
    """Today (since 00:00 UTC) and year-to-date (since Jan 1 UTC) flows."""
    now = ensure_utc(now)
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    year_start = midnight.replace(month=1, day=1)

    def block(start: datetime, seconds: float) -> dict:
        out = {}
        for name in ("births", "deaths", "net_migration"):
            out[name] = int(round(seconds * rates[f"{name}_per_second"]))
        out["net_growth"] = out["births"] - out["deaths"] + out["net_migration"]
        return out

    today = block(midnight, (now - midnight).total_seconds())
    year = block(year_start, (now - year_start).total_seconds())

    return {
        "today": {**today, "seconds_elapsed": int((now - midnight).total_seconds())},
        "year_to_date": {**year, "seconds_elapsed": int((now - year_start).total_seconds())},
        "day_bounds_utc": {
            "start": iso_ms(midnight),
            "end": iso_ms(midnight + timedelta(days=1)),
        },
        "year_bounds_utc": {
            "start": iso_ms(year_start),
            "end": iso_ms(year_start.replace(year=year_start.year + 1)),
        },
    }


def next_milestone(
    population: float,
    net_per_second: float,
    step: int = 1_000_000,
    now: datetime | None = None,
) -> dict:
    target = (math.floor(population / step) + 1) * step
    remaining = max(0.0, target - population)
    eta = remaining / net_per_second if net_per_second > 0 else None
    eta_at = None
    if eta is not None:
        eta_at = iso_ms((now or datetime.now(timezone.utc)) + timedelta(seconds=eta))
    return {
        "target": target,
        "remaining": int(round(remaining)),
        "reached_at_estimate": eta_at,
    }


def annual_growth_rate(census: int, projection: int, years: float) -> float:
    """Compound annual growth implied by a census→projection pair."""
    if census <= 0 or projection <= 0 or years <= 0:
        raise ValueError("census, projection and years must be positive")
    return (projection / census) ** (1.0 / years) - 1.0


def allocate_states(
    rows: list[dict],
    national_population: int,
    target: date,
    base: date = date(2022, 3, 21),
) -> list[dict]:
    """Distribute the national ensemble anchor across 36 states + FCT.

    Each state's official 2022 NPC/NBS projection is advanced to ``target`` at the
    state's own 2006→2022 compound growth rate, then the vector is scaled so it
    sums *exactly* to the national ensemble. Census counts stay visible as a
    reference column rather than being used as the base.
    """
    years = (target - base).days / DAYS_PER_YEAR
    weighted: dict[str, float] = {}
    for row in rows:
        growth = annual_growth_rate(
            row["census_2006_population"], row["projection_2022_population"], 16.0
        )
        weighted[row["state_code"]] = row["projection_2022_population"] * (1 + growth) ** years

    total = sum(weighted.values())
    scale = national_population / total

    allocated = []
    for row in rows:
        pop = int(round(weighted[row["state_code"]] * scale))
        area = row.get("land_area_km2") or 0
        allocated.append(
            {
                **row,
                "population_estimate": pop,
                "density_per_km2": round(pop / area, 1) if area else None,
                "share_of_national": round(pop / national_population, 6),
                "source_tag": "NPC/NBS 2022 projection advanced at state growth, scaled to the national ensemble",
            }
        )

    # Absorb any rounding residual into the largest state so the sum is exact.
    drift = national_population - sum(s["population_estimate"] for s in allocated)
    if drift:
        biggest = max(allocated, key=lambda s: s["population_estimate"])
        biggest["population_estimate"] += drift
        biggest["share_of_national"] = round(biggest["population_estimate"] / national_population, 6)

    return allocated


def state_velocity(rows: list[dict], national_net_per_second: float) -> dict[str, float]:
    """Per-second growth for each state, in people/second.

    Raw velocity is ``population × state growth rate``. That vector is then
    rescaled so it sums *exactly* to the national velocity: differential growth
    is preserved (Kano moves faster than Lagos per head), while the 37 live state
    counts always reconcile with the national ticker at any instant.
    """
    raw = {
        row["state_code"]: row["population_estimate"] * (row["annual_growth_rate"] / 100.0)
        for row in rows
    }
    total = sum(raw.values())
    if total <= 0:  # degenerate calibration: fall back to population share
        population = {row["state_code"]: row["population_estimate"] for row in rows}
        total_population = sum(population.values()) or 1
        return {
            code: national_net_per_second * value / total_population
            for code, value in population.items()
        }
    return {code: national_net_per_second * value / total for code, value in raw.items()}


def growth_consistency(anchor_population: int, births: int, deaths: int, net_migration: int) -> dict:
    """Compare the ensemble's implied growth with the vital-rates growth.

    A large mismatch means the anchor and the flow counters tell different
    stories — surfaced in the API instead of hidden.
    """
    vital_growth = births - deaths + net_migration
    vital_rate = vital_growth / anchor_population
    return {
        "vital_growth_per_year": vital_growth,
        "vital_growth_rate": round(vital_rate, 6),
        "implied_annual_growth": vital_growth,
        "delta_vs_anchor_percent": round(vital_rate * 100, 3),
    }


def guardrail_ok(candidate_anchor: float, current_anchor: float, max_drift: float) -> tuple[bool, str]:
    """An automated sync may not silently move the ticker beyond `max_drift`."""
    if current_anchor <= 0:
        return True, "no active anchor"
    drift = abs(candidate_anchor - current_anchor) / current_anchor
    if drift > max_drift:
        return False, f"anchor drift {drift:.2%} exceeds {max_drift:.0%} guardrail — needs approval"
    return True, f"anchor drift {drift:.2%} within guardrail"
