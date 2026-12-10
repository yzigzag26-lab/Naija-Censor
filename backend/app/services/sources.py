"""External dataset ingestion: UN Data Portal, World Bank, HDX/GRID3 (TAD §2.3).

Every fetcher is defensive: a timeout, schema change or rate limit produces a
`fallback` audit row and the bundled snapshot stays in force. The ticker never
depends on a third-party API being up.
"""

from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import dataset, engine
from ..config import settings
from ..models import DataSourceSync, ModelParameters
from . import model, news

log = logging.getLogger("naija.sources")

WORLD_BANK_BASE = "https://api.worldbank.org/v2/country/NGA/indicator"
UN_POP_URL = (
    "https://population.un.org/dataportalapi/api/v1/data/indicators/49/locations/566"
    "/start/2024/end/2026?format=json&pagingInHeader=false"
)
HDX_GRID3_URL = "https://data.humdata.org/api/3/action/package_search?q=grid3%20nigeria&rows=1"

PLAUSIBLE_POPULATION = (180_000_000, 300_000_000)


def _client() -> httpx.Client:
    return httpx.Client(
        timeout=settings.http_timeout_seconds,
        headers={"User-Agent": "NaijaCensorBot/1.0 (demographic intelligence)"},
        follow_redirects=True,
    )


def _audit(db: Session, source: str, status: str, count: int, message: str, latency: float, payload: dict | None = None) -> None:
    db.add(
        DataSourceSync(
            source_name=source,
            status=status,
            records_ingested=count,
            message=message[:800],
            payload_json=json.dumps(payload)[:4000] if payload else None,
            latency_ms=round(latency * 1000, 1),
            fetched_at=datetime.now(timezone.utc),
        )
    )
    db.commit()


def fetch_un_population() -> tuple[int | None, str]:
    started = time.perf_counter()
    try:
        with _client() as client:
            response = client.get(UN_POP_URL)
            response.raise_for_status()
            data = response.json()
        rows = data.get("data") or []
        candidates: list[tuple[str, int]] = []
        for row in rows:
            value = row.get("value")
            year = str(row.get("timeLabel") or row.get("time") or "")
            if isinstance(value, (int, float)) and value > 0:
                candidates.append((year, int(round(value))))
        if not candidates:
            raise ValueError("no numeric population rows in UN payload")
        candidates.sort(key=lambda item: item[0])
        year, value = candidates[-1]
        if not PLAUSIBLE_POPULATION[0] <= value <= PLAUSIBLE_POPULATION[1]:
            raise ValueError(f"implausible UN value {value:,}")
        return value, f"UN Data Portal {year}: {value:,} (latency {time.perf_counter() - started:.2f}s)"
    except Exception as exc:
        return None, f"UN Data Portal unreachable ({type(exc).__name__}) — dated dataset retained"


def fetch_world_bank(indicator: str) -> tuple[float | None, str]:
    url = f"{WORLD_BANK_BASE}/{indicator}?format=json&per_page=10"
    try:
        with _client() as client:
            response = client.get(url)
            response.raise_for_status()
            payload = response.json()
        if not isinstance(payload, list) or len(payload) < 2 or not payload[1]:
            raise ValueError("unexpected World Bank payload")
        rows = [row for row in payload[1] if row.get("value") is not None]
        if not rows:
            raise ValueError("World Bank returned no non-null observations")
        rows.sort(key=lambda row: row.get("date", ""))
        latest = rows[-1]
        return float(latest["value"]), f"{indicator} {latest.get('date')}: {latest['value']}"
    except Exception as exc:
        return None, f"World Bank {indicator} unavailable ({type(exc).__name__}) — dated dataset retained"


def fetch_hdx_grid3() -> tuple[int | None, str]:
    """HDX/GRID3 exposes metadata via CKAN; national totals come from the CSV import."""
    try:
        with _client() as client:
            response = client.get(HDX_GRID3_URL)
            response.raise_for_status()
            payload = response.json()
        results = payload.get("result", {}).get("results", [])
        if not results:
            raise ValueError("no GRID3 dataset found on HDX")
        title = results[0].get("title", "GRID3 Nigeria")
        return None, f"HDX reachable — '{title}' metadata cached; run scripts/import_grid3.py for LGA-level totals"
    except Exception as exc:
        return None, f"HDX/GRID3 unreachable ({type(exc).__name__}) — metadata not refreshed"


def sync_datasets(db: Session, actor: str = "cron") -> dict:
    """Refresh UN/World Bank/HDX, then recalibrate under guardrails.

    The committed dataset stays the baseline. Live values only replace the member
    they belong to, are dated to today, and the ensemble is recomputed with the
    same inverse-variance maths the offline build uses.
    """
    cal = dataset.calibration()
    today = datetime.now(timezone.utc).date()
    notes: list[str] = []
    sources_ok = 0
    overrides: dict[str, tuple[int, object]] = {}

    un_value, un_msg = fetch_un_population()
    if un_value:
        overrides["un_wpp_2024"] = (un_value, today)
        sources_ok += 1
        notes.append(un_msg)
        _audit(db, "UN Data Portal", "ok", 1, un_msg, 0.0, {"population": un_value})
    else:
        notes.append(un_msg)
        _audit(db, "UN Data Portal", "fallback", 0, un_msg, 0.0)

    wb_pop, wb_msg = fetch_world_bank("SP.POP.TOTL")
    if wb_pop:
        value = int(round(wb_pop))
        if PLAUSIBLE_POPULATION[0] <= value <= PLAUSIBLE_POPULATION[1]:
            overrides["world_bank_pop"] = (value, today)
            sources_ok += 1
            notes.append(wb_msg)
            _audit(db, "World Bank Open Data", "ok", 1, wb_msg, 0.0, {"population": value})
        else:
            notes.append(f"World Bank value {value:,} rejected as implausible")
            _audit(db, "World Bank Open Data", "error", 0, f"implausible value {value:,}", 0.0)
    else:
        notes.append(wb_msg)
        _audit(db, "World Bank Open Data", "fallback", 0, wb_msg, 0.0)

    _, grid_msg = fetch_hdx_grid3()
    grid_ok = grid_msg.startswith("HDX reachable")
    if grid_ok:
        sources_ok += 1
    notes.append(grid_msg)
    _audit(db, "GRID3 / WorldPop (HDX)", "ok" if grid_ok else "fallback", 0, grid_msg, 0.0)

    # Build aligned members: dataset vintage unless a live override arrived.
    aligned = []
    for member in cal.members:
        value, as_of = overrides.get(member.key, (member.value, member.as_of))
        aligned.append(
            engine.EnsembleMember(
                key=member.key,
                label=member.label,
                value=int(round(engine.align_value(value, member.annual_growth, as_of, today))),
                weight=0.0,
                as_of=as_of.isoformat(),
                source=member.source,
                url=member.url,
                method=member.method,
                variance_note=member.variance_note,
                tier=member.tier,
                raw_value=int(value),
                sd_relative=member.sd_relative,
                annual_growth=member.annual_growth,
                license=member.license,
            )
        )
    anchor = engine.combine_ensemble(
        aligned,
        shared_floor=cal.shared_uncertainty_floor,
        max_single_weight=cal.max_single_weight,
        draws=int(cal.monte_carlo.get("draws", 20_000)),
        seed=int(cal.monte_carlo.get("seed", 20261210)),
        interval=float(cal.monte_carlo.get("interval", 0.95)),
        census_floor=cal.census_gap_floor_margin,
        max_margin=cal.max_margin,
    )

    births = float(cal.vital.births)
    deaths = float(cal.vital.deaths)
    net_migration = float(cal.vital.net_migration)
    cbr, cbr_msg = fetch_world_bank("SP.DYN.CBRT.IN")
    cdr, cdr_msg = fetch_world_bank("SP.DYN.CDRT.IN")
    if cbr and 20 <= cbr <= 60:
        births = anchor.population * cbr / 1000
        notes.append(cbr_msg)
    else:
        notes.append("crude birth rate kept at the UN WPP 2026 flow")
    if cdr and 3 <= cdr <= 25:
        deaths = anchor.population * cdr / 1000
        notes.append(cdr_msg)
    else:
        notes.append("crude death rate kept at the UN WPP 2026 flow")

    speeds = engine.speed_vector(births, deaths, net_migration)

    current = db.scalars(
        select(ModelParameters).where(ModelParameters.is_active.is_(True)).order_by(ModelParameters.id.desc())
    ).first()
    current_anchor = current.anchor_population if current else anchor.population
    allowed, reason = engine.guardrail_ok(anchor.population, current_anchor, settings.max_auto_anchor_drift)

    anchor_changed = abs(anchor.population - current_anchor) > 1000
    changed = False
    if allowed:
        model.apply_calibration(
            db,
            anchor_population=anchor.population,
            births_per_second=speeds["births_per_second"],
            deaths_per_second=speeds["deaths_per_second"],
            net_migration_per_second=speeds["net_migration_per_second"],
            confidence_margin=anchor.confidence_margin,
            ci_low=anchor.ci_low,
            ci_high=anchor.ci_high,
            ci_level=anchor.ci_level,
            data_vintage=today.isoformat(),
            weights={m.key: m.weight for m in anchor.members},
            ensemble=json.loads(model.ensemble_json(anchor, cal)),
            notes=(
                f"Automated sync · {sources_ok}/3 dataset APIs reachable · "
                f"anchor {anchor.population:,} ±{anchor.confidence_margin:.2%}"
                + ("" if sources_ok else " — dated dataset retained")
            ),
            actor=actor,
        )
        changed = True
    else:
        notes.append(f"Calibration withheld — {reason}")

    return {
        "anchor_population": anchor.population,
        "anchor_changed": changed and anchor_changed,
        "guardrail": reason,
        "notes": notes,
    }


def latest_status(db: Session) -> list[dict]:
    rows = db.scalars(select(DataSourceSync).order_by(DataSourceSync.fetched_at.desc()).limit(80)).all()
    seen: dict[str, dict] = {}
    for row in rows:
        if row.source_name in seen:
            continue
        seen[row.source_name] = {
            "source_name": row.source_name,
            "status": row.status,
            "records_ingested": row.records_ingested,
            "latency_ms": row.latency_ms,
            "message": row.message,
            "fetched_at": engine.ensure_utc(row.fetched_at)
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z"),
        }
    order = [
        "UN Data Portal",
        "World Bank Open Data",
        "GRID3 / WorldPop (HDX)",
        "Institutional portals",
        "Google News RSS",
    ]
    return sorted(seen.values(), key=lambda item: order.index(item["source_name"]) if item["source_name"] in order else 99)


def run_full_sync(db: Session, actor: str = "cron") -> dict:
    started = datetime.now(timezone.utc)
    dataset = sync_datasets(db, actor=actor)
    news_report = news.ingest_news(db)
    institutional_report = news.ingest_institutions(db)
    finished = datetime.now(timezone.utc)
    statuses = latest_status(db)
    return {
        "ok": True,
        "started_utc": started,
        "finished_utc": finished,
        "anchor_population": dataset["anchor_population"],
        "anchor_changed": dataset["anchor_changed"],
        "guardrail": dataset["guardrail"],
        "sources": statuses,
        "news_ingested": news_report["inserted"],
        "notes": dataset["notes"]
        + [f"news engine: {news_report['engine']}"]
        + ([f"portals: {', '.join(institutional_report['notes'])}"] if institutional_report["notes"] else []),
    }


def ensure_baseline_sync_rows(db: Session) -> None:
    """On first boot, write honest 'fallback/bundled' audit rows."""
    if db.scalars(select(DataSourceSync).limit(1)).first():
        return
    now = datetime.now(timezone.utc)
    for name, message in [
        (
            "UN Data Portal",
            "dated dataset active (vintage 2026-12-10) — run sync for live values",
        ),
        (
            "World Bank Open Data",
            "dated dataset active (vintage 2026-12-10) — run sync for live values",
        ),
        (
            "GRID3 / WorldPop (HDX)",
            "dated dataset active (GRID3 v3.0, 2025-08-29) — run sync for live metadata",
        ),
        ("Google News RSS", "bundled sample signals active — run sync for live articles"),
    ]:
        db.add(
            DataSourceSync(
                source_name=name,
                status="fallback",
                records_ingested=0,
                message=message,
                latency_ms=None,
                fetched_at=now,
            )
        )
    db.commit()
