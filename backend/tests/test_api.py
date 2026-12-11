from __future__ import annotations

from datetime import datetime

import pytest

from app.config import settings


def test_health_reports_configuration(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["anchor_population"] > 180_000_000


def test_live_payload_contract(client):
    response = client.get("/api/v1/population/live")
    assert response.status_code == 200
    body = response.json()

    assert datetime.fromisoformat(body["server_utc"].replace("Z", "+00:00"))
    assert body["current_population"] > 240_000_000
    assert 0.015 <= body["confidence_margin"] <= 0.04
    assert body["confidence_band"]["low"] < body["current_population"] < body["confidence_band"]["high"]
    assert body["ci_level"] == 0.95
    assert body["net_per_second"] > 0
    assert body["today"]["births"] > body["today"]["deaths"]
    assert body["next_milestone"]["remaining"] >= 0
    # Provenance travels with the live number.
    assert body["sources_count"] >= 4
    assert body["data_vintage"]
    assert body["precision"]["caveat"]
    assert body["precision"]["growth_check"]["vital_growth_per_year"] > 0
    assert abs(sum(body["precision"]["weights"].values()) - 1) < 1e-6


def test_states_sum_to_anchor_and_support_filters(client):
    response = client.get("/api/v1/population/states")
    assert response.status_code == 200
    body = response.json()
    states = body["states"]

    assert body["count"] == 37
    assert sum(s["population_estimate"] for s in states) == body["national_population"]
    assert all(s["density_per_km2"] for s in states)
    assert all(s["projection_2022_population"] for s in states)
    assert all(s["census_2006_population"] for s in states)
    assert sum(s["census_2006_population"] for s in states) == 140_431_790

    sw = client.get("/api/v1/population/states", params={"zone": "South West"}).json()
    assert sw["count"] == 6
    assert {s["geopolitical_zone"] for s in sw["states"]} == {"South West"}

    densest = client.get("/api/v1/population/states", params={"sort": "-density_per_km2"}).json()
    assert densest["states"][0]["state_name"] == "Lagos"
    sparsest = client.get("/api/v1/population/states", params={"sort": "density_per_km2"}).json()
    assert sparsest["states"][0]["state_name"] == "Taraba"

    named = client.get("/api/v1/population/states", params={"sort": "state_name"}).json()
    assert named["states"][0]["state_name"] == "Abia"

    missing = client.get("/api/v1/population/states/ZZ")
    assert missing.status_code == 404


def test_every_state_has_a_live_count_that_reconciles(client):
    body = client.get("/api/v1/population/states").json()
    states = body["states"]

    assert all(state["net_per_second"] > 0 for state in states)
    assert all(state["live_population"] for state in states)
    assert all(state["anchor_timestamp"].endswith("Z") for state in states)
    # The 37 live state counts sum to the live national figure (integer rounding).
    assert abs(sum(state["live_population"] for state in states) - body["national_live_population"]) <= 40
    # ...and the 37 rates are exactly the national rate.
    assert sum(state["net_per_second"] for state in states) == pytest.approx(
        body["national_net_per_second"], rel=1e-9
    )
    # Live values are ahead of the frozen anchor once time has passed.
    assert sum(state["live_population"] for state in states) >= body["national_population"]


def test_zones_cover_all_37_states(client):
    zones = client.get("/api/v1/population/zones").json()
    assert len(zones) == 6
    assert sum(zone["states"] for zone in zones) == 37
    assert abs(sum(zone["share_of_national"] for zone in zones) - 1) < 1e-3


def test_news_feed_returns_only_verified(client):
    body = client.get("/api/v1/news/verified?page_size=50").json()
    assert body["total"] >= 1
    assert all(item["is_verified"] for item in body["items"])
    assert all(item["ai_summary"] for item in body["items"])

    filtered = client.get("/api/v1/news/verified?category=CENSUS").json()
    assert all(item["metric_category"] == "CENSUS" for item in filtered["items"])


def test_methodology_exposes_weights_and_guardrails(client):
    body = client.get("/api/v1/methodology").json()
    assert abs(sum(body["weights"].values()) - 1) < 1e-9
    assert len(body["members"]) == 4
    assert body["guardrails"]
    assert body["ai_extraction_schema"]["credibility_score"]
    assert body["ci_low"] < body["anchor_population"] < body["ci_high"]
    assert body["ci_level"] == 0.95
    assert body["dataset"]["calibration"]["members"] == 4
    assert len(body["reference_points"]) >= 5
    assert body["precision_ceiling"]
    assert all(link["url"].startswith("https://") for link in body["source_links"])
    assert any("2006" in guard for guard in body["guardrails"]) is False  # caveats live elsewhere


def test_provenance_endpoint_lists_every_input_with_dates(client):
    body = client.get("/api/v1/data/provenance").json()
    assert len(body["members"]) == 4
    assert all(member["url"].startswith("https://") for member in body["members"])
    assert all(member["as_of"] for member in body["members"])
    assert all(member["license"] for member in body["members"])
    assert body["vital"]["year"] == 2026
    assert any(point["key"] == "census_2006" for point in body["reference_points"])
    assert len(body["caveats"]) >= 5


def test_sync_falls_back_gracefully_without_network(client, monkeypatch):
    # Force instant failures instead of waiting on DNS/TLS in CI.
    import app.services.sources as sources

    monkeypatch.setattr(sources, "fetch_un_population", lambda: (None, "offline in tests"))
    monkeypatch.setattr(sources, "fetch_world_bank", lambda indicator: (None, "offline in tests"))
    monkeypatch.setattr(sources, "fetch_hdx_grid3", lambda: (None, "offline in tests"))
    monkeypatch.setattr(
        sources.news, "ingest_news", lambda db, limit=None: {"scanned": 0, "inserted": 0, "errors": [], "engine": "heuristic"}
    )

    response = client.post("/api/v1/internal/sync")
    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["anchor_population"] > 200_000_000
    assert any("offline in tests" in note for note in body["notes"])

    statuses = client.get("/api/v1/sources/status").json()
    assert {row["source_name"] for row in statuses} >= {"UN Data Portal", "World Bank Open Data"}


def test_admin_endpoints_enforce_token_when_enabled(client, monkeypatch):
    monkeypatch.setattr(settings, "require_admin_token", True)
    assert client.post("/api/v1/internal/sync").status_code == 401
    assert client.post("/api/v1/internal/sync", headers={"X-Admin-Token": "wrong"}).status_code == 401

    ok = client.post("/api/v1/internal/ingest-news", headers={"X-Admin-Token": settings.admin_token})
    assert ok.status_code == 200
    monkeypatch.setattr(settings, "require_admin_token", False)
