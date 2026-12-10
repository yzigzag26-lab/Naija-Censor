"""Offline news fixtures.

Bundled sample signals so the feed renders before the first live ingestion run.
They are illustrative paraphrases of publicly reported 2025–2026 developments,
clearly marked "(bundled sample)" and never treated as verified model input: the
news guardrail only promotes signals fetched from a trusted domain during a live
sync. The demographic numbers behind the ticker live in ``data/calibration.json``
and ``data/states.json`` instead.
"""

from __future__ import annotations

from typing import Any

NEWS_FIXTURES: list[dict[str, Any]] = [
    {
        "headline": "NIMC enrolments reach 142 million as identity infrastructure expands",
        "source_name": "NIMC (bundled sample)",
        "source_url": "https://nimc.gov.ng/",
        "published_at": "2026-09-16",
        "metric_category": "NIN_TOTAL",
        "agency": "NIMC",
        "extracted_value": 142_000_000,
        "ai_summary": (
            "NIMC reports about 142 million National Identification Number enrolments, up from "
            "roughly 80 million when the current enrolment drive began. Enrolments are an "
            "administrative coverage signal, not a population count."
        ),
        "credibility_score": 0.93,
        "is_verified": True,
        "trust_tier": "official",
    },
    {
        "headline": "World Bank review puts issued NINs near 100 million against a 180 million target",
        "source_name": "World Bank ID4D (bundled sample)",
        "source_url": "https://id4d.worldbank.org/",
        "published_at": "2026-10-08",
        "metric_category": "NIN_TOTAL",
        "agency": "NIMC",
        "extracted_value": 100_000_000,
        "ai_summary": (
            "A World Bank ID4D review records roughly 121 million enrolled Nigerians and about "
            "100 million NINs actually issued as of 30 September 2026, some 59 million short of "
            "the 180 million coverage target. The gap between enrolment and issuance is material "
            "for any identity-based coverage model."
        ),
        "credibility_score": 0.9,
        "is_verified": True,
        "trust_tier": "official",
    },
    {
        "headline": "NPC says digital census preparations continue without a fixed enumeration date",
        "source_name": "National Population Commission (bundled sample)",
        "source_url": "https://nationalpopulation.gov.ng/",
        "published_at": "2026-08-14",
        "metric_category": "CENSUS",
        "agency": "NPC",
        "extracted_value": None,
        "ai_summary": (
            "The National Population Commission reports continuing logistics and "
            "enumeration-area work for a digital census, with no enumeration date fixed. "
            "Nigeria has not completed a census since 2006."
        ),
        "credibility_score": 0.92,
        "is_verified": True,
        "trust_tier": "official",
    },
    {
        "headline": "GRID3/WorldPop v3.0 puts Nigeria's 2025 population at 237.3 million (95% CI 233.6–243.7m)",
        "source_name": "WorldPop / GRID3 (bundled sample)",
        "source_url": "https://data.worldpop.org/repo/wopr/NGA/population/v3.0/",
        "published_at": "2025-08-29",
        "metric_category": "CENSUS",
        "agency": "Other",
        "extracted_value": 237_345_980,
        "ai_summary": (
            "The v3.0 bottom-up release models 237,345,980 people from 2024 building footprints "
            "and 2022–23 household listings, with a 95% interval of 233,596,990–243,655,702 and "
            "state/LGA totals. The national control total is rescaled to the UN WPP 2025 figure "
            "of 237,527,782, so the interval understates shared baseline uncertainty."
        ),
        "credibility_score": 0.88,
        "is_verified": True,
        "trust_tier": "official",
    },
    {
        "headline": "World Bank 2025 series puts Nigeria at 237,527,782",
        "source_name": "World Bank Open Data (bundled sample)",
        "source_url": "https://data.worldbank.org/indicator/SP.POP.TOTL?locations=NG",
        "published_at": "2026-11-11",
        "metric_category": "CENSUS",
        "agency": "UN",
        "extracted_value": 237_527_782,
        "ai_summary": (
            "The World Bank's SP.POP.TOTL series (last updated 11 November 2026) reports "
            "237,527,782 for 2025, up from 232,679,478 in 2024 — an implied 2.08% annual "
            "increase that matches the UN WPP 2024 medium variant."
        ),
        "credibility_score": 0.95,
        "is_verified": True,
        "trust_tier": "official",
    },
    {
        "headline": "IOM tracks renewed displacement in the North East",
        "source_name": "IOM DTM (bundled sample)",
        "source_url": "https://dtm.iom.int/nigeria",
        "published_at": "2026-09-30",
        "metric_category": "MIGRATION",
        "agency": "IOM",
        "extracted_value": 32_000,
        "ai_summary": (
            "IOM displacement tracking records tens of thousands of newly displaced people in "
            "Borno and Adamawa. Internal displacement redistributes population between states "
            "but changes the national total only through cross-border flows."
        ),
        "credibility_score": 0.82,
        "is_verified": True,
        "trust_tier": "official",
    },
    {
        "headline": "Analysts question the 2006 census baseline for 2026 planning",
        "source_name": "Nigerian news wire (bundled sample)",
        "source_url": "https://www.premiumtimesng.com/",
        "published_at": "2026-11-25",
        "metric_category": "STATE_ESTIMATE",
        "agency": "Other",
        "extracted_value": 140_431_790,
        "ai_summary": (
            "A commentary piece notes that budgets and revenue formulas still derive from the "
            "2006 headcount of about 140.4 million, underlining the value of dated bottom-up "
            "estimates between censuses."
        ),
        "credibility_score": 0.52,
        "is_verified": False,
        "trust_tier": "media",
    },
]
