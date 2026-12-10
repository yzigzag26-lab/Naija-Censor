"""External dataset ingestion: UN Data Portal, World Bank, HDX/GRID3 (TAD §2.3).

Every fetcher is defensive: a timeout, schema change or rate limit produces a
`fallback` audit row and the bundled snapshot stays in force. The ticker never
depends on a third-party API being up.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import engine
from ..config import settings
from ..models import DataSourceSync, ModelParameters
from ..seed_data import ENSEMBLE_SNAPSHOTS, VITAL_ANNUAL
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
    import json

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
        return None, f"UN Data Portal unreachable ({type(exc).__name__}) — bundled snapshot retained"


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
        return None, f"World Bank {indicator} unavailable ({type(exc).__name__}) — bundled snapshot retained"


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
    """Refresh UN/World Bank/HDX, then recalibrate under guardrails."""
    notes: list[str] = []
    sources_ok = 0
    member_values = {row["key"]: row["value"] for row in ENSEMBLE_SNAPSHOTS}
    annual = {k: VITAL_ANNUAL[k] for k in ("births", "deaths", "net_migration")}

    un_value, un_msg = fetch_un_population()
    if un_value:
        member_values["un_medium"] = un_value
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
            member_values["un_medium"] = value if not un_value else round((member_values["un_medium"] + value) / 2)
            sources_ok += 1
            notes.append(wb_msg)
            _audit(db, "World Bank Open Data", "ok", 1, wb_msg, 0.0, {"population": value})
        else:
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

    # Crude rates -> annual flows (only when the API gives plausible values).
    cbr, cbr_msg = fetch_world_bank("SP.DYN.CBRT.IN")
    cdr, cdr_msg = fetch_world_bank("SP.DYN.CDRT.IN")
    candidate_anchor_pre = engine.compute_anchor(
        engine.build_members([{**row, "value": member_values[row["key"]]} for row in ENSEMBLE_SNAPSHOTS])
    ).population
    if cbr and 20 <= cbr <= 60:
        annual["births"] = candidate_anchor_pre * cbr / 1000
        notes.append(cbr_msg)
    if cdr and 3 <= cdr <= 25:
        annual["deaths"] = candidate_anchor_pre * cdr / 1000
        notes.append(cdr_msg)
    if (cbr is None) or (cdr is None):
        notes.append("vital rates kept at bundled NDHS/UN WPP values")

    # Recompute the ensemble and vital velocity.
    candidate_members = engine.build_members(
        [{**row, "value": member_values[row["key"]]} for row in ENSEMBLE_SNAPSHOTS]
    )
    anchor = engine.compute_anchor(candidate_members)
    speeds = engine.speed_vector(annual["births"], annual["deaths"], annual["net_migration"])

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
            notes=(
                f"Automated sync · {sources_ok}/3 dataset APIs reachable · "
                f"anchor {anchor.population:,} ±{anchor.confidence_margin:.2%}"
                + ("" if sources_ok else " — bundled snapshots retained")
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
        ("UN Data Portal", "bundled snapshot active — run sync for live values"),
        ("World Bank Open Data", "bundled snapshot active — run sync for live values"),
        ("GRID3 / WorldPop (HDX)", "bundled snapshot active — run sync for live values"),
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
