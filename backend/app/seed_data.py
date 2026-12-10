"""Bundled calibration snapshots.

These are *fallback* values so the engine is deterministic and fully functional
offline (preview environments, first boot, or when UN/World Bank/HDX APIs are
rate-limited). Every value carries its own provenance so the methodology page can
show exactly what the ticker is anchored to. Run `POST /api/v1/internal/sync`
with network access to refresh them from the live APIs.

Values are approximate public-domain reference points (2006 NPC census, UN WPP,
GRID3/WorldPop, NDHS, NIMC/NPC releases) and are intentionally conservative —
they are inputs to a transparent ensemble, not a claim of census accuracy.
"""

from __future__ import annotations

from typing import Any

# --- Ensemble members (FR-03) ---------------------------------------------
# Weights must sum to 1.0. Each member is a national population estimate with
# its own provenance, used to compute the weighted anchor and the CI.
ENSEMBLE_SNAPSHOTS: list[dict[str, Any]] = [
    {
        "key": "grid3_bottom_up",
        "label": "GRID3 Nigeria / WorldPop bottom-up",
        "value": 231_800_000,
        "weight": 0.40,
        "as_of": "2024-11-30",
        "source": "GRID3 Nigeria + WorldPop constrained building-footprint estimates (HDX)",
        "url": "https://data.humdata.org/dataset/grid3-nigeria-settlement-data",
        "method": "Satellite-derived rooftop counts aggregated to LGA, summed to national.",
        "variance_note": "Strong on urban expansion, weaker where imagery is stale.",
    },
    {
        "key": "un_medium",
        "label": "UN Population Division (WPP medium variant)",
        "value": 237_527_000,
        "weight": 0.30,
        "as_of": "2025-07-01",
        "source": "UN Data Portal, WPP 2024 revision, location 566 (Nigeria)",
        "url": "https://population.un.org/dataportal/data/indicators/49/locations/566/start/2025/end/2030",
        "method": "Age-sex cohort-component projection from the 2006 census baseline.",
        "variance_note": "Smooth macro curve; lags localized shocks by 1–2 years.",
    },
    {
        "key": "admin_calibrated",
        "label": "NPC / NIMC / NBS administrative floor",
        "value": 226_400_000,
        "weight": 0.20,
        "as_of": "2025-09-30",
        "source": "NPC statements, NIMC NIN enrolment, NBS birth-registration coverage",
        "url": "https://nationalpopulation.gov.ng/",
        "method": "Identity + birth-registration coverage expanded by inverse coverage rate.",
        "variance_note": "Undercounts unregistered citizens; strict lower bound.",
    },
    {
        "key": "migration_adjusted",
        "label": "IOM DTM migration & shock adjustment",
        "value": 234_600_000,
        "weight": 0.10,
        "as_of": "2025-06-30",
        "source": "IOM DTM Nigeria, UNHCR displacement tracking",
        "url": "https://dtm.iom.int/nigeria",
        "method": "UN medium variant nudged by verified IDP and cross-border flow signals.",
        "variance_note": "Highest uncertainty; small weight to limit shock amplification.",
    },
]

# --- Vital dynamics (FR-02) ------------------------------------------------
# Annual national flows. Crude rates anchored to NDHS 2023-24 and UN WPP.
VITAL_ANNUAL: dict[str, Any] = {
    "births": 8_620_000,
    "deaths": 2_665_000,
    "net_migration": -35_000,
    "as_of": "2025-07-01",
    "sources": [
        {
            "label": "NDHS 2023-24 — fertility & mortality",
            "url": "https://dhsprogram.com/publications/publication-FR393-DHS-Final-Reports.cfm",
        },
        {
            "label": "UN WPP 2024 — births, deaths, net migration",
            "url": "https://population.un.org/wpp/",
        },
    ],
    "notes": (
        "Crude birth rate ≈ 37.1/1,000 and crude death rate ≈ 11.5/1,000 applied to the "
        "ensemble anchor; net migration includes verified IDP and cross-border flows."
    ),
}

# --- State seed: 36 states + FCT ------------------------------------------
# (code, name, capital, zone, 2006 census, 2023-30 growth %, TFR, median age, area km²)
STATE_SEED: list[tuple[str, str, str, str, int, float, float, float, float]] = [
    ("AB", "Abia", "Umuahia", "South East", 2_845_380, 2.3, 4.1, 21.6, 6_320),
    ("AD", "Adamawa", "Yola", "North East", 3_178_950, 2.6, 5.6, 17.4, 36_917),
    ("AK", "Akwa Ibom", "Uyo", "South South", 3_920_208, 2.6, 4.0, 20.6, 7_081),
    ("AN", "Anambra", "Awka", "South East", 4_182_032, 2.4, 4.0, 21.9, 4_844),
    ("BA", "Bauchi", "Bauchi", "North East", 4_676_465, 3.1, 6.2, 16.4, 45_837),
    ("BY", "Bayelsa", "Yenagoa", "South South", 1_704_515, 2.5, 4.2, 20.9, 10_773),
    ("BE", "Benue", "Makurdi", "North Central", 4_253_641, 2.9, 5.2, 17.9, 34_059),
    ("BO", "Borno", "Maiduguri", "North East", 4_171_104, 2.7, 6.0, 16.7, 70_898),
    ("CR", "Cross River", "Calabar", "South South", 2_892_988, 2.4, 4.4, 20.3, 20_156),
    ("DE", "Delta", "Asaba", "South South", 4_112_445, 2.5, 4.1, 20.8, 17_698),
    ("EB", "Ebonyi", "Abakaliki", "South East", 2_176_947, 2.6, 4.6, 20.9, 5_670),
    ("ED", "Edo", "Benin City", "South South", 3_233_366, 2.4, 4.0, 21.0, 17_802),
    ("EK", "Ekiti", "Ado Ekiti", "South West", 2_398_957, 2.2, 4.0, 21.4, 6_353),
    ("EN", "Enugu", "Enugu", "South East", 3_267_837, 2.3, 4.0, 21.8, 7_161),
    ("GO", "Gombe", "Gombe", "North East", 2_365_040, 3.0, 6.1, 16.6, 18_879),
    ("IM", "Imo", "Owerri", "South East", 3_927_563, 2.3, 4.2, 21.7, 5_530),
    ("JI", "Jigawa", "Dutse", "North West", 4_361_002, 3.3, 6.5, 16.1, 23_154),
    ("KD", "Kaduna", "Kaduna", "North West", 6_113_503, 3.1, 5.9, 17.0, 46_053),
    ("KN", "Kano", "Kano", "North West", 9_401_288, 3.2, 6.3, 16.4, 20_131),
    ("KT", "Katsina", "Katsina", "North West", 5_801_584, 3.3, 6.6, 16.0, 24_192),
    ("KE", "Kebbi", "Birnin Kebbi", "North West", 3_256_541, 3.2, 6.4, 16.2, 36_800),
    ("KO", "Kogi", "Lokoja", "North Central", 3_314_043, 2.5, 5.0, 18.4, 29_833),
    ("KW", "Kwara", "Ilorin", "North Central", 2_371_089, 2.6, 4.8, 19.2, 36_825),
    ("LA", "Lagos", "Ikeja", "South West", 9_113_605, 3.2, 3.9, 21.2, 3_577),
    ("NA", "Nasarawa", "Lafia", "North Central", 1_869_377, 3.0, 5.4, 18.0, 27_117),
    ("NI", "Niger", "Minna", "North Central", 3_954_772, 3.1, 5.6, 17.6, 76_363),
    ("OG", "Ogun", "Abeokuta", "South West", 3_751_140, 3.0, 4.3, 20.7, 16_762),
    ("ON", "Ondo", "Akure", "South West", 3_460_877, 2.3, 4.4, 20.5, 15_500),
    ("OS", "Osun", "Osogbo", "South West", 3_416_959, 2.2, 4.1, 21.0, 9_251),
    ("OY", "Oyo", "Ibadan", "South West", 5_580_894, 2.4, 4.2, 20.4, 28_454),
    ("PL", "Plateau", "Jos", "North Central", 3_206_531, 2.7, 5.1, 18.0, 30_913),
    ("RI", "Rivers", "Port Harcourt", "South South", 5_198_716, 2.7, 4.0, 20.9, 11_077),
    ("SO", "Sokoto", "Sokoto", "North West", 3_702_676, 3.3, 6.7, 15.9, 25_973),
    ("TA", "Taraba", "Jalingo", "North East", 2_294_800, 2.8, 5.7, 17.2, 54_473),
    ("YO", "Yobe", "Damaturu", "North East", 2_321_339, 3.0, 6.0, 16.6, 45_502),
    ("ZA", "Zamfara", "Gusau", "North West", 3_278_873, 3.3, 6.6, 16.0, 39_762),
    ("FC", "Federal Capital Territory", "Abuja", "North Central", 1_405_201, 4.0, 4.4, 20.1, 7_315),
]

ZONE_ORDER = ["North West", "North East", "North Central", "South West", "South East", "South South"]

# --- News fixtures (offline fallback for the ingestion pipeline) -----------
# Clearly marked as bundled sample signals; live ingestion replaces them with
# real articles and Gemini-extracted values when network access exists.
NEWS_FIXTURES: list[dict[str, Any]] = [
    {
        "headline": "NIMC passes 120 million NIN enrolments nationwide",
        "source_name": "NIMC (bundled sample)",
        "source_url": "https://demo.naijacensor.local/signals/nimc-nin-120m",
        "published_at": "2025-11-18",
        "metric_category": "NIN_TOTAL",
        "agency": "NIMC",
        "extracted_value": 120_000_000,
        "ai_summary": (
            "NIMC reports more than 120 million National Identification Numbers issued, "
            "a new administrative floor signal for the identity-coverage model."
        ),
        "credibility_score": 0.94,
        "is_verified": True,
        "trust_tier": "official",
    },
    {
        "headline": "Birth registration coverage climbs but 20 million children still unregistered",
        "source_name": "NPC / UNICEF (bundled sample)",
        "source_url": "https://demo.naijacensor.local/signals/birth-registration-gap",
        "published_at": "2025-10-29",
        "metric_category": "BIRTH_REGISTRY",
        "agency": "NPC",
        "extracted_value": 20_000_000,
        "ai_summary": (
            "Officials estimate about 20 million under-five children remain without birth "
            "certificates, implying an upward coverage correction in the fertility model."
        ),
        "credibility_score": 0.88,
        "is_verified": True,
        "trust_tier": "official",
    },
    {
        "headline": "NPC reaffirms commitment to digital census before next general elections",
        "source_name": "NPC (bundled sample)",
        "source_url": "https://demo.naijacensor.local/signals/npc-digital-census",
        "published_at": "2025-11-04",
        "metric_category": "CENSUS",
        "agency": "NPC",
        "extracted_value": None,
        "ai_summary": (
            "The National Population Commission says logistics and enumeration-area "
            "preparations for a digital census are continuing; no enumeration date is fixed."
        ),
        "credibility_score": 0.9,
        "is_verified": True,
        "trust_tier": "official",
    },
    {
        "headline": "IOM tracks fresh displacement in the North East as camps swell",
        "source_name": "IOM DTM (bundled sample)",
        "source_url": "https://demo.naijacensor.local/signals/iom-dtm-displacement",
        "published_at": "2025-11-12",
        "metric_category": "MIGRATION",
        "agency": "IOM",
        "extracted_value": 32_000,
        "ai_summary": (
            "IOM displacement tracking records roughly 32,000 newly displaced people in "
            "Borno and Adamawa, feeding the migration-shock adjustment."
        ),
        "credibility_score": 0.82,
        "is_verified": True,
        "trust_tier": "official",
    },
    {
        "headline": "NBS puts unemployment and cost-of-living pressure at the centre of new survey",
        "source_name": "NBS (bundled sample)",
        "source_url": "https://demo.naijacensor.local/signals/nbs-household-survey",
        "published_at": "2025-11-21",
        "metric_category": "OTHER",
        "agency": "NBS",
        "extracted_value": None,
        "ai_summary": (
            "The National Bureau of Statistics publishes a household survey on welfare and "
            "migration intentions; no headline population figure is stated."
        ),
        "credibility_score": 0.86,
        "is_verified": True,
        "trust_tier": "official",
    },
    {
        "headline": "Analysts question reliability of 2006 census baseline for 2026 planning",
        "source_name": "Nigerian news wire (bundled sample)",
        "source_url": "https://demo.naijacensor.local/signals/baseline-critique",
        "published_at": "2025-11-25",
        "metric_category": "STATE_ESTIMATE",
        "agency": "Other",
        "extracted_value": 140_431_790,
        "ai_summary": (
            "A commentary piece notes that budgets are still derived from the 2006 headcount "
            "of about 140.4 million, underlining the value of bottom-up estimates."
        ),
        "credibility_score": 0.52,
        "is_verified": False,
        "trust_tier": "media",
    },
]
