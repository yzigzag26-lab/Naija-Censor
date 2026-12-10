"""Refresh the dated calibration dataset from live statistical APIs.

The app ships with a reviewed vintage in ``app/data/calibration.json``; this
script updates it in place when the upstream publishers release new numbers.
It never invents a value, never touches the vital-flow block without a UN
response, and refuses implausible results.

Usage
-----
    python scripts/refresh_calibration.py --dry-run     # show the diff
    python scripts/refresh_calibration.py               # write the file

What it can refresh without credentials
---------------------------------------
* World Bank ``SP.POP.TOTL`` (population) and ``SP.DYN.CBRT.IN`` / ``SP.DYN.CDRT.IN``
  (crude birth/death rates) via the Open Data JSON API.
* UN Data Portal population totals (best-effort; schema changes are tolerated).

What it does not touch
----------------------
* The UN WPP births/deaths/net-migration block. Those counts come from the WPP
  bulk download, which is not exposed as a stable JSON endpoint. Edit
  ``vital`` in the JSON by hand after a WPP revision, with the new vintage.
* GRID3/WorldPop: update the member value from a new vX.Y release and cite the
  release date in ``source``. ``scripts/import_grid3.py`` handles state/LGA CSVs.

After a successful run, reseed with::

    python -c "from app.seed import bootstrap; bootstrap()"

or POST /api/v1/internal/recalibrate (admin) against the running API.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx  # noqa: E402

CALIBRATION = Path(__file__).resolve().parent.parent / "app" / "data" / "calibration.json"
WORLD_BANK = "https://api.worldbank.org/v2/country/NGA/indicator/{indicator}?format=json&per_page=20"
UN_POP = (
    "https://population.un.org/dataportalapi/api/v1/data/indicators/49/locations/566"
    "/start/2024/end/2030?format=json&pagingInHeader=false"
)
TIMEOUT = 20.0
PLAUSIBLE_TOTAL = (230_000_000, 270_000_000)


def get_json(url: str) -> dict | list:
    with httpx.Client(timeout=TIMEOUT, follow_redirects=True, headers={"User-Agent": "NaijaCensor-refresh/1.0"}) as client:
        response = client.get(url)
        response.raise_for_status()
        return response.json()


def world_bank_series(indicator: str) -> list[tuple[int, float]]:
    payload = get_json(WORLD_BANK.format(indicator=indicator))
    if not isinstance(payload, list) or len(payload) < 2 or not payload[1]:
        raise ValueError(f"unexpected World Bank payload for {indicator}")
    rows = [
        (int(row["date"]), float(row["value"]))
        for row in payload[1]
        if row.get("value") is not None and str(row.get("date", "")).isdigit()
    ]
    return sorted(rows)


def un_population() -> tuple[int, str] | None:
    try:
        payload = get_json(UN_POP)
    except Exception:
        return None
    rows = payload.get("data", []) if isinstance(payload, dict) else []
    candidates: list[tuple[str, int]] = []
    for row in rows:
        value = row.get("value")
        year = str(row.get("timeLabel") or row.get("time") or "")
        if isinstance(value, (int, float)) and value > 0:
            candidates.append((year, int(round(value))))
    if not candidates:
        return None
    candidates.sort(key=lambda item: item[0])
    return candidates[-1][1], candidates[-1][0]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="print the diff without writing")
    parser.add_argument("--force", action="store_true", help="write even if an API value looks implausible")
    args = parser.parse_args()

    doc = json.loads(CALIBRATION.read_text())
    today = datetime.now(timezone.utc).date()
    changes: list[str] = []
    failures: list[str] = []

    members = {m["key"]: m for m in doc["members"]}

    # --- World Bank population ------------------------------------------------
    try:
        series = world_bank_series("SP.POP.TOTL")
        year, value = series[-1]
        total = int(round(value))
        if not (PLAUSIBLE_TOTAL[0] <= total <= PLAUSIBLE_TOTAL[1]) and not args.force:
            failures.append(f"World Bank {year} total {total:,} outside plausible range — not applied")
        else:
            member = members["world_bank_pop"]
            previous = series[-2][1] if len(series) > 1 else None
            member["value"] = total
            member["as_of"] = f"{year}-07-01"
            if previous:
                member["annual_growth"] = round(value / previous - 1, 8)
            member["source"] = (
                f"World Bank Open Data, indicator SP.POP.TOTL (NGA), last updated {today.isoformat()}"
            )
            changes.append(f"world_bank_pop → {total:,} ({year}), growth {member['annual_growth']:.3%}")
    except Exception as exc:  # pragma: no cover - network dependent
        failures.append(f"World Bank population unavailable ({type(exc).__name__})")

    # --- UN population (best effort) ------------------------------------------
    un = un_population()
    if un:
        value, year = un
        if PLAUSIBLE_TOTAL[0] <= value <= PLAUSIBLE_TOTAL[1] or args.force:
            member = members["un_wpp_2024"]
            member["value"] = value
            member["as_of"] = f"{year}-07-01"
            changes.append(f"un_wpp_2024 → {value:,} ({year})")
        else:
            failures.append(f"UN {year} total {value:,} outside plausible range — not applied")
    else:
        failures.append("UN Data Portal unavailable or schema changed — UN member left untouched")

    # --- Crude rates as a sanity check ---------------------------------------
    try:
        cbr = world_bank_series("SP.DYN.CBRT.IN")[-1]
        cdr = world_bank_series("SP.DYN.CDRT.IN")[-1]
        implied = (cbr[1] - cdr[1]) / 10  # per 1,000 → percent per year
        checks = doc["vital"].setdefault("cross_checks", [])
        for label, (year, value) in (
            ("World Bank crude birth rate", cbr),
            ("World Bank crude death rate", cdr),
        ):
            for item in checks:
                if item["label"].startswith(label):
                    item["value"] = value
                    item["url"] = f"https://data.worldbank.org/indicator/?locations=NG"
                    item["label"] = f"{label} {year}"
        changes.append(f"crude rates {cbr[0]}: CBR {cbr[1]:.2f}, CDR {cdr[1]:.2f} → implied {implied:.2f}%/yr")
    except Exception as exc:  # pragma: no cover - network dependent
        failures.append(f"World Bank crude rates unavailable ({type(exc).__name__})")

    doc["generated_at"] = datetime(today.year, today.month, today.day, tzinfo=timezone.utc).isoformat().replace("+00:00", "Z")
    doc["notes"] = (
        "Every member is a published population estimate or projection with its own vintage. "
        f"Last refreshed {today.isoformat()} by scripts/refresh_calibration.py."
    )

    total_now = members["world_bank_pop"]["value"]
    print(f"calibration: {CALIBRATION}")
    print(f"anchor member (World Bank): {total_now:,}")
    for change in changes:
        print(f"  + {change}")
    for failure in failures:
        print(f"  ! {failure}")

    if args.dry_run:
        print("\ndry run — nothing written")
        return 1 if failures else 0

    CALIBRATION.write_text(json.dumps(doc, indent=2) + "\n")
    print(f"\nwrote {CALIBRATION.name}; reseed with `python -c \"from app.seed import bootstrap; bootstrap()\"`")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
