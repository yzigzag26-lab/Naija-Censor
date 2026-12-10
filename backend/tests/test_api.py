from __future__ import annotations

from datetime import datetime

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
    assert body["current_population"] > 200_000_000
    assert 0 < body["confidence_margin"] <= 0.03
    assert body["confidence_band"]["low"] < body["current_population"] < body["confidence_band"]["high"]
    assert body["net_per_second"] > 0
    assert body["today"]["births"] > body["today"]["deaths"]
    assert body["next_milestone"]["remaining"] >= 0


def test_states_sum_to_anchor_and_support_filters(client):
    response = client.get("/api/v1/population/states")
    assert response.status_code == 200
    body = response.json()
    states = body["states"]

    assert body["count"] == 37
    assert sum(s["population_estimate"] for s in states) == body["national_population"]
    assert all(s["density_per_km2"] for s in states)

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
