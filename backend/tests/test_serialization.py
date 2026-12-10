"""Regression tests for the hydration bug.

The ticker is hydrated from API timestamps. ECMAScript only standardises 3
fractional digits, so any microsecond precision in a response can make a browser
produce `Invalid Date`, render `—` on the client while the server rendered
numbers, and trigger React's "Text content does not match server-rendered HTML".
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from app.schemas import iso_ms

ISO_MS = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$")
TOO_PRECISE = re.compile(r"T\d\d:\d\d:\d\d\.\d{4,}")


def test_iso_ms_truncates_microseconds():
    aware = datetime(2026, 12, 10, 14, 22, 10, 507536, tzinfo=timezone.utc)
    assert iso_ms(aware) == "2026-12-10T14:22:10.507Z"


def test_iso_ms_handles_naive_and_offsets():
    assert iso_ms(datetime(2026, 1, 2, 3, 4, 5, 999999)) == "2026-01-02T03:04:05.999Z"
    lagos = timezone(timedelta(hours=1))
    assert iso_ms(datetime(2026, 1, 1, 1, 0, 0, 0, tzinfo=lagos)) == "2026-01-01T00:00:00.000Z"
    assert iso_ms(None) is None


def test_live_timestamps_are_millisecond_precision(client):
    body = client.get("/api/v1/population/live").json()
    assert ISO_MS.match(body["server_utc"]), body["server_utc"]
    assert ISO_MS.match(body["anchor_timestamp"]), body["anchor_timestamp"]


def test_no_endpoint_emits_microsecond_timestamps(client):
    paths = [
        "/api/v1/population/live",
        "/api/v1/population/states",
        "/api/v1/population/states/LA",
        "/api/v1/population/zones",
        "/api/v1/news/verified?page_size=50",
        "/api/v1/news/signals",
        "/api/v1/methodology",
        "/api/v1/data/provenance",
        "/api/v1/sources/status",
        "/api/v1/internal/calibration-history",
        "/api/v1/health",
    ]
    for path in paths:
        raw = client.get(path).text
        offenders = TOO_PRECISE.findall(raw)
        assert not offenders, f"{path} emitted microsecond timestamps: {offenders[:3]}"


def test_frontend_payloads_are_parseable_iso(client):
    """Every timestamp must be a string JavaScript can parse without fixes."""
    live = client.get("/api/v1/population/live").json()
    for key in ("server_utc", "anchor_timestamp"):
        assert isinstance(live[key], str)
    sources = client.get("/api/v1/sources/status").json()
    assert all(isinstance(row["fetched_at"], str) and row["fetched_at"].endswith("Z") for row in sources)
    states = client.get("/api/v1/population/states").json()
    assert all(isinstance(state["updated_at"], str) for state in states["states"])
