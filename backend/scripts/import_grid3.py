"""Import state/LGA population totals from a GRID3 Nigeria or WorldPop CSV.

The bundled seed is a transparent reference model; this script swaps in a real
bottom-up dataset without touching the app code.

Usage
-----
    python scripts/import_grid3.py data/grid3_nigeria_lga.csv \
        --state-column ADM1_EN --population-column T_TL \
        --source-tag "GRID3 v4.1 · LGA summed to state"

The importer:
  1. sums every LGA row into its state (case/whitespace tolerant name matching),
  2. normalises FCT aliases,
  3. optionally rescales the vector so states still sum to the national anchor,
  4. stamps source_tag so the UI shows provenance,
  5. busts the API cache.
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db import SessionLocal, cache  # noqa: E402
from app.models import StateDemographics  # noqa: E402
from app.services import model  # noqa: E402

ALIASES = {
    "fct": "federal capital territory",
    "fct abuja": "federal capital territory",
    "abuja": "federal capital territory",
    "federal capital territory fct": "federal capital territory",
    "akwa-ibom": "akwa ibom",
    "cross-river": "cross river",
    "benue state": "benue",
}


def normalise(name: str) -> str:
    key = " ".join(name.strip().lower().replace("_", " ").split())
    return ALIASES.get(key, key)


def main() -> int:
    parser = argparse.ArgumentParser(description="Import GRID3/WorldPop state population totals")
    parser.add_argument("csv_path", type=Path)
    parser.add_argument("--state-column", default="ADM1_EN", help="column holding the state name")
    parser.add_argument("--population-column", default="T_TL", help="column holding the population total")
    parser.add_argument("--source-tag", default="GRID3 Nigeria · imported CSV")
    parser.add_argument(
        "--no-scale",
        action="store_true",
        help="keep imported totals verbatim instead of rescaling to the national anchor",
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if not args.csv_path.exists():
        print(f"CSV not found: {args.csv_path}", file=sys.stderr)
        return 1

    totals: dict[str, float] = defaultdict(float)
    skipped = 0
    with args.csv_path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            print("CSV has no header row", file=sys.stderr)
            return 1
        missing = {args.state_column, args.population_column} - set(reader.fieldnames)
        if missing:
            print(f"Missing column(s): {sorted(missing)}. Found: {reader.fieldnames}", file=sys.stderr)
            return 1
        for row in reader:
            state = normalise(row.get(args.state_column) or "")
            raw = (row.get(args.population_column) or "").replace(",", "").strip()
            if not state or not raw:
                skipped += 1
                continue
            try:
                value = float(raw)
            except ValueError:
                skipped += 1
                continue
            if value > 0:
                totals[state] += value

    if not totals:
        print("No usable rows found.", file=sys.stderr)
        return 1

    with SessionLocal() as db:
        rows = {normalise(row.state_name): row for row in db.query(StateDemographics).all()}
        anchor = model.get_active_params(db).anchor_population
        matched = {name: value for name, value in totals.items() if name in rows}
        unmatched = sorted(set(totals) - set(rows))

        scale = 1.0
        if not args.no_scale and matched:
            scale = anchor / sum(matched.values())

        print(f"CSV rows usable: {sum(1 for _ in totals)} states · skipped rows: {skipped}")
        print(f"Matched {len(matched)} of {len(totals)} state names")
        if unmatched:
            print(f"Unmatched names (fix or map in ALIASES): {unmatched}")
        print(f"Scaling factor: {scale:.6f} · target anchor: {anchor:,}")

        if args.dry_run:
            for name in sorted(matched):
                print(f"  {rows[name].state_name:<32} {matched[name] * scale:>15,.0f}")
            return 0

        for name, value in matched.items():
            row = rows[name]
            row.population_estimate = int(round(value * scale))
            row.source_tag = args.source_tag
        db.commit()
        cache.invalidate()
        print(f"Updated {len(matched)} states. Recompute denormalised shares via /api/v1/population/states.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
