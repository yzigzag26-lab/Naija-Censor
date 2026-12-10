"""Verification gate + deterministic extraction fallback."""

from __future__ import annotations

from app.services.news import (
    gemini_extract,
    heuristic_extract,
    trust_tier,
    _extract_number,
)
from app.config import settings


def test_trust_tiers():
    assert trust_tier("https://nationalpopulation.gov.ng/press/a") == "official"
    assert trust_tier("https://data.worldbank.org/indicator/SP.POP.TOTL") == "official"
    assert trust_tier("https://www.reuters.com/world/africa/nigeria") == "media"
    assert trust_tier("https://example.blogspot.com/post") == "unknown"


def test_number_extraction_handles_units_and_commas():
    assert _extract_number("NIMC has issued 120 million NINs") == 120_000_000
    assert _extract_number("about 20,000,000 children remain unregistered") == 20_000_000
    # Values above 500M are rejected: they are budgets/currency, not demographic counts.
    assert _extract_number("the census cost ₦2 billion") is None
    assert _extract_number("no numbers in this sentence") is None


def test_heuristic_extracts_official_signal():
    extraction = heuristic_extract(
        "NPC begins digital census enumeration training",
        "The National Population Commission (NPC) said 1,200 enumerators will be trained in Kano.",
        "https://nationalpopulation.gov.ng/press/release",
    )
    assert extraction.is_relevant is True
    assert extraction.agency == "NPC"
    assert extraction.metric_category == "CENSUS"
    assert extraction.extracted_value == 1_200
    assert extraction.credibility >= settings.ai_min_credibility
    assert extraction.engine == "heuristic-v1"


def test_low_trust_source_is_not_verified(client):
    from app.db import SessionLocal
    from app.models import DemographicNewsSignal
    from app.services.news import _persist
    from sqlalchemy import select

    with SessionLocal() as db:
        extraction = heuristic_extract(
            "Nigeria population might be 300 million, blogger claims",
            "A blog post argues the population is 300 million without citing any agency.",
            "https://randomblog.example/post",
        )
        inserted = _persist(
            db,
            headline="Nigeria population might be 300 million, blogger claims",
            source_name="Random blog",
            source_url="https://randomblog.example/post",
            published_at=None,
            body="A blog post argues the population is 300 million.",
            extraction=extraction,
        )
        db.commit()
        if inserted:
            row = db.scalars(
                select(DemographicNewsSignal).where(
                    DemographicNewsSignal.source_url == "https://randomblog.example/post"
                )
            ).first()
            assert row is not None
            assert row.is_verified is False


def test_verified_feed_excludes_unverified(client):
    body = client.get("/api/v1/news/verified?page_size=50").json()
    urls = {item["source_url"] for item in body["items"]}
    assert "https://randomblog.example/post" not in urls


def test_gemini_extraction_is_optional(monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", None)
    assert gemini_extract("headline", "body", "https://nimc.gov.ng/") is None
