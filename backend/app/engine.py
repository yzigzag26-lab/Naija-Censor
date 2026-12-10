"""The weighted-ensemble demographic engine (TAD §2.4).

Pure functions only — no I/O — so the maths is unit-testable and identical in
the API, the workers and the tests.

    P_anchor = 0.40*P_grid3 + 0.30*P_un + 0.20*P_admin + 0.10*P_migration
    V_net    = (births - deaths + net_migration) / 31,536,000
    P_live(t)= P_anchor + (t_now - t_anchor) * V_net
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from .timeutil import iso_ms

SECONDS_PER_YEAR = 31_536_000.0


@dataclass(frozen=True)
class EnsembleMember:
    key: str
    label: str
    value: int
    weight: float
    as_of: str
    source: str
    url: str
    method: str
    variance_note: str

    def as_dict(self) -> dict:
        return {
            "key": self.key,
            "label": self.label,
            "value": self.value,
            "weight": self.weight,
            "as_of": self.as_of,
            "source": self.source,
            "url": self.url,
            "method": self.method,
            "variance_note": self.variance_note,
            "contribution": round(self.value * self.weight),
        }


@dataclass(frozen=True)
class AnchorResult:
    population: int
    weighted_mean: float
    weighted_sd: float
    confidence_margin: float
    members: list[EnsembleMember]


def build_members(raw: list[dict]) -> list[EnsembleMember]:
    members = [EnsembleMember(**row) for row in raw]
    total = sum(m.weight for m in members)
    if not math.isclose(total, 1.0, abs_tol=1e-6):
        raise ValueError(f"ensemble weights must sum to 1.0 (got {total:.6f})")
    if any(m.value <= 0 for m in members):
        raise ValueError("ensemble member values must be positive")
    return members


def compute_anchor(members: list[EnsembleMember]) -> AnchorResult:
    mean = sum(m.value * m.weight for m in members)
    variance = sum(m.weight * (m.value - mean) ** 2 for m in members)
    sd = math.sqrt(variance)
    # 1 SD of the ensemble spread, floored/capped so the UI pill stays honest
    # (never claims more precision than 1.2%, never exceeds 3%).
    margin = min(0.03, max(0.012, sd / mean))
    return AnchorResult(
        population=int(round(mean)),
        weighted_mean=mean,
        weighted_sd=sd,
        confidence_margin=round(margin, 4),
        members=members,
    )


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


def next_milestone(population: float, net_per_second: float, step: int = 1_000_000) -> dict:
    target = (math.floor(population / step) + 1) * step
    remaining = max(0.0, target - population)
    eta = remaining / net_per_second if net_per_second > 0 else None
    eta_at = None
    if eta is not None:
        eta_at = iso_ms(datetime.now(timezone.utc) + timedelta(seconds=eta))
    return {
        "target": target,
        "remaining": int(round(remaining)),
        "reached_at_estimate": eta_at,
    }


def allocate_states(rows: list[dict], national_population: int, reference_year: int) -> list[dict]:
    """Distribute the national anchor across 36 states + FCT.

    Each state's 2006 census count is projected forward with its own growth rate,
    then the vector is scaled (pro-rata) so it sums *exactly* to the national
    ensemble anchor. This keeps state rows internally consistent with the ticker
    instead of drifting from it.
    """
    weighted = {}
    for row in rows:
        years = reference_year - 2006
        weighted[row["state_code"]] = row["census_2006_population"] * (
            1 + row["annual_growth_rate"] / 100
        ) ** years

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
                "source_tag": "NPC 2006 census + state growth model, scaled to ensemble anchor",
            }
        )

    # Absorb any rounding residual into the largest state so the sum is exact.
    drift = national_population - sum(s["population_estimate"] for s in allocated)
    if drift:
        biggest = max(allocated, key=lambda s: s["population_estimate"])
        biggest["population_estimate"] += drift
        biggest["share_of_national"] = round(biggest["population_estimate"] / national_population, 6)

    return allocated


def guardrail_ok(candidate_anchor: float, current_anchor: float, max_drift: float) -> tuple[bool, str]:
    """An automated sync may not silently move the ticker beyond `max_drift`."""
    if current_anchor <= 0:
        return True, "no active anchor"
    drift = abs(candidate_anchor - current_anchor) / current_anchor
    if drift > max_drift:
        return False, f"anchor drift {drift:.2%} exceeds {max_drift:.0%} guardrail — needs approval"
    return True, f"anchor drift {drift:.2%} within guardrail"
