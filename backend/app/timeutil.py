"""Timestamp helpers shared by the engine, schemas and routers."""

from __future__ import annotations

from datetime import datetime, timezone


def iso_ms(value: datetime | None) -> str | None:
    """ISO-8601 with **milliseconds** only.

    ECMAScript's Date Time String Format allows at most 3 fractional digits;
    engines such as Safari return Invalid Date for microsecond precision. The
    ticker is hydrated from these strings, so canonicalising here removes an
    entire class of cross-browser hydration failures.
    """
    if value is None:
        return None
    moment = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    moment = moment.astimezone(timezone.utc).replace(
        microsecond=(moment.microsecond // 1000) * 1000
    )
    return moment.isoformat(timespec="milliseconds").replace("+00:00", "Z")
