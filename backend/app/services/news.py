"""AI news + institutional signal ingestion (TAD §2.7, FR-04).

Flow: fetch RSS/portals → clean text → Gemini structured extraction (if a key is
configured) → rule-based verification gate → persist. If Gemini is unavailable
the deterministic extractor runs instead, so the pipeline is never a no-op and
always labels which engine produced a row.
"""

from __future__ import annotations

import html
import logging
import re
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urlparse

import feedparser
import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..models import DataSourceSync, DemographicNewsSignal

log = logging.getLogger("naija.news")

RSS_FEEDS = [
    "https://news.google.com/rss/search?q=Nigeria+population+NPC+OR+NIMC+OR+census&hl=en-NG&gl=NG&ceid=NG:en",
    "https://news.google.com/rss/search?q=Nigeria+birth+registration+OR+NIN+enrolment&hl=en-NG&gl=NG&ceid=NG:en",
    "https://news.google.com/rss/search?q=Nigeria+IDP+displacement+IOM&hl=en-NG&gl=NG&ceid=NG:en",
]

INSTITUTIONAL_SOURCES = [
    {
        "agency": "NPC",
        "name": "NPC — National Population Commission",
        "url": "https://nationalpopulation.gov.ng/",
    },
    {
        "agency": "NBS",
        "name": "NBS — National Bureau of Statistics",
        "url": "https://nigerianstat.gov.ng/",
    },
    {
        "agency": "NIMC",
        "name": "NIMC — National Identity Management Commission",
        "url": "https://nimc.gov.ng/",
    },
]

OFFICIAL_DOMAINS = (
    ".gov.ng",
    "nationalpopulation.gov.ng",
    "nimc.gov.ng",
    "nigerianstat.gov.ng",
    "un.org",
    "worldbank.org",
    "iom.int",
    "dhsprogram.com",
    "unhcr.org",
    "undp.org",
    "worldpop.org",
    "humdata.org",
)
TRUSTED_MEDIA = (
    "reuters.com",
    "apnews.com",
    "bbc.co.uk",
    "bbc.com",
    "premiumtimesng.com",
    "punchng.com",
    "guardian.ng",
    "businessday.ng",
    "thisdaylive.com",
    "vanguardngr.com",
    "thecable.ng",
)

AGENCY_PATTERNS = {
    "NPC": r"\b(NPC|National Population Commission)\b",
    "NIMC": r"\b(NIMC|National Identity Management Commission)\b",
    "NBS": r"\b(NBS|National Bureau of Statistics)\b",
    "UN": r"\b(United Nations|UN Population|UNFPA|WPP)\b",
    "IOM": r"\b(IOM|International Organization for Migration|DTM)\b",
    "UNICEF": r"\bUNICEF\b",
    "World Bank": r"\bWorld Bank\b",
}

CATEGORY_PATTERNS = [
    ("NIN_TOTAL", r"\b(NIN|National Identification Number|enrol(?:ment|ments))\b"),
    ("BIRTH_REGISTRY", r"\b(birth registration|birth certificate|registered births)\b"),
    ("CENSUS", r"\b(census|headcount|enumeration)\b"),
    ("MIGRATION", r"\b(migration|displaced|IDP|refugee|border)\b"),
    ("STATE_ESTIMATE", r"\b(population of|residents|state population)\b"),
]

RELEVANCE = re.compile(
    r"\b(population|demograph\w*|census|headcount|birth|fertility|mortality|migration|"
    r"displac\w*|IDP|NIN|NIMC|NPC|NBS|enrol\w*|residents|citizens)\b",
    re.IGNORECASE,
)

NUMBER_RE = re.compile(
    r"(?P<num>\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*(?P<unit>million|billion|thousand|m\b|bn\b)?",
    re.IGNORECASE,
)


@dataclass
class Extraction:
    is_relevant: bool
    agency: str
    metric_category: str
    extracted_value: int | None
    summary: str
    credibility: float
    engine: str


def trust_tier(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    if host.endswith(".gov.ng") or any(host.endswith(d) for d in OFFICIAL_DOMAINS):
        return "official"
    if any(host.endswith(d) for d in TRUSTED_MEDIA):
        return "media"
    return "unknown"


def _first_sentence(text: str, limit: int = 240) -> str:
    text = re.sub(r"\s+", " ", html.unescape(text or "")).strip()
    if not text:
        return ""
    match = re.split(r"(?<=[.!?])\s", text, maxsplit=1)
    sentence = match[0]
    return sentence if len(sentence) <= limit else sentence[: limit - 1].rstrip() + "…"


def _extract_number(text: str) -> int | None:
    best: int | None = None
    for match in NUMBER_RE.finditer(text):
        raw = match.group("num").replace(",", "")
        try:
            value = float(raw)
        except ValueError:
            continue
        unit = (match.group("unit") or "").lower()
        if unit in {"million", "m"}:
            value *= 1_000_000
        elif unit in {"billion", "bn"}:
            value *= 1_000_000_000
        elif unit == "thousand":
            value *= 1_000
        # Only treat plausible demographic counts as the headline figure.
        if 1_000 <= value <= 500_000_000:
            best = int(value) if best is None else max(best, int(value))
    return best


def heuristic_extract(headline: str, body: str, source_url: str) -> Extraction:
    text = f"{headline}. {body}"
    tier = trust_tier(source_url)
    agency = next((name for name, pat in AGENCY_PATTERNS.items() if re.search(pat, text, re.I)), "Other")
    category = next((name for name, pat in CATEGORY_PATTERNS if re.search(pat, text, re.I)), "OTHER")
    relevant = bool(RELEVANCE.search(text))
    value = _extract_number(text)
    summary = _first_sentence(body) or _first_sentence(headline)

    score = 0.30
    if tier == "official":
        score += 0.34
    elif tier == "media":
        score += 0.14
    if agency != "Other":
        score += 0.16
    if value is not None:
        score += 0.08
    if category != "OTHER":
        score += 0.06
    score = round(min(0.98, score), 2)

    return Extraction(
        is_relevant=relevant,
        agency=agency,
        metric_category=category,
        extracted_value=value,
        summary=summary or _first_sentence(headline),
        credibility=score,
        engine="heuristic-v1",
    )


GEMINI_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "is_relevant_to_nigeria_demographics": {"type": "BOOLEAN"},
        "agency_or_source": {"type": "STRING"},
        "metric_category": {"type": "STRING"},
        "extracted_numeric_value": {"type": "INTEGER", "nullable": True},
        "summary_one_sentence": {"type": "STRING"},
        "credibility_score": {"type": "NUMBER"},
    },
    "required": [
        "is_relevant_to_nigeria_demographics",
        "agency_or_source",
        "metric_category",
        "summary_one_sentence",
        "credibility_score",
    ],
}


def gemini_extract(headline: str, body: str, source_url: str) -> Extraction | None:
    """Structured extraction with Gemini; returns None when unavailable."""
    if not settings.gemini_api_key:
        return None

    prompt = (
        "You are a demographic intelligence analyst for Nigeria. Read the article and extract "
        "the structured signal. Only mark it relevant if it contains a concrete demographic "
        "claim about Nigeria (population, births, deaths, migration/IDP, census, NIN or birth "
        "registration). credibility_score reflects how directly an official agency is quoted "
        "and how specific the figure is; do not inflate it.\n\n"
        f"SOURCE URL: {source_url}\nHEADLINE: {headline}\nARTICLE:\n{body[:6000]}"
    )
    url = f"{settings.gemini_endpoint}/{settings.gemini_model}:generateContent"
    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.1,
            "responseMimeType": "application/json",
            "responseSchema": GEMINI_SCHEMA,
        },
    }
    try:
        with httpx.Client(timeout=settings.http_timeout_seconds) as client:
            response = client.post(url, params={"key": settings.gemini_api_key}, json=payload)
            response.raise_for_status()
            data = response.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        import json

        parsed = json.loads(text)
        return Extraction(
            is_relevant=bool(parsed.get("is_relevant_to_nigeria_demographics")),
            agency=str(parsed.get("agency_or_source") or "Other"),
            metric_category=str(parsed.get("metric_category") or "OTHER"),
            extracted_value=parsed.get("extracted_numeric_value"),
            summary=str(parsed.get("summary_one_sentence") or "")[:500],
            credibility=round(float(parsed.get("credibility_score") or 0.0), 2),
            engine="gemini-2.5-flash",
        )
    except Exception as exc:  # network, quota, schema — all fall back
        log.warning("gemini extraction failed, falling back to heuristic: %s", exc)
        return None


def _persist(
    db: Session,
    *,
    headline: str,
    source_name: str,
    source_url: str,
    published_at: datetime | None,
    body: str,
    extraction: Extraction,
) -> bool:
    exists = db.scalars(
        select(DemographicNewsSignal).where(DemographicNewsSignal.source_url == source_url)
    ).first()
    if exists:
        return False

    tier = trust_tier(source_url)
    verified = bool(
        extraction.is_relevant
        and extraction.credibility >= settings.ai_min_credibility
        and tier == "official"
    )
    db.add(
        DemographicNewsSignal(
            headline=headline[:400],
            source_name=source_name[:150],
            source_url=source_url,
            published_at=published_at,
            metric_category=extraction.metric_category,
            agency=extraction.agency,
            extracted_value=extraction.extracted_value,
            ai_summary=extraction.summary or _first_sentence(headline),
            credibility_score=extraction.credibility,
            is_verified=verified,
            trust_tier=tier,
            extraction_engine=extraction.engine,
            raw_excerpt=body[:1200],
        )
    )
    return True


def _record_sync(db: Session, source: str, status: str, count: int, message: str, latency: float) -> None:
    db.add(
        DataSourceSync(
            source_name=source,
            status=status,
            records_ingested=count,
            message=message[:800],
            latency_ms=round(latency * 1000, 1),
            fetched_at=datetime.now(timezone.utc),
        )
    )


def ingest_news(db: Session, limit: int | None = None) -> dict:
    """Fetch, extract and store signals. Returns a small report."""
    limit = limit or settings.max_news_items_per_run
    started = time.perf_counter()
    fetched = 0
    inserted = 0
    errors: list[str] = []

    for feed_url in RSS_FEEDS:
        feed_start = time.perf_counter()
        try:
            response = httpx.get(
                feed_url,
                timeout=settings.news_fetch_timeout_seconds,
                headers={"User-Agent": "NaijaCensorBot/1.0 (+demographic research)"},
                follow_redirects=True,
            )
            response.raise_for_status()
            parsed = feedparser.parse(response.content)
            entries = parsed.entries[:limit]
            source_name = feed_url.split("q=")[1].split("&")[0].replace("+", " ")[:60]
            for entry in entries:
                headline = html.unescape(getattr(entry, "title", "")).strip()
                link = getattr(entry, "link", feed_url)
                summary = html.unescape(getattr(entry, "summary", "") or "")
                published = None
                if getattr(entry, "published_parsed", None):
                    published = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
                extraction = gemini_extract(headline, summary, link) or heuristic_extract(
                    headline, summary, link
                )
                if not extraction.is_relevant:
                    continue
                if _persist(
                    db,
                    headline=headline,
                    source_name=getattr(entry, "source", {}).get("title", source_name)
                    if isinstance(getattr(entry, "source", None), dict)
                    else source_name,
                    source_url=link,
                    published_at=published,
                    body=summary,
                    extraction=extraction,
                ):
                    inserted += 1
            fetched += len(entries)
            db.commit()
            _record_sync(
                db,
                "Google News RSS",
                "ok",
                inserted,
                f"scanned {len(entries)} items from {source_name}",
                time.perf_counter() - feed_start,
            )
            db.commit()
        except Exception as exc:
            db.rollback()
            log.warning("RSS ingest failed for %s: %s", feed_url, exc)
            errors.append(f"{feed_url}: {exc}")
            _record_sync(
                db,
                "Google News RSS",
                "fallback",
                0,
                f"feed unreachable ({type(exc).__name__}) — bundled signals remain active",
                time.perf_counter() - feed_start,
            )
            db.commit()

    return {
        "scanned": fetched,
        "inserted": inserted,
        "errors": errors,
        "latency_ms": round((time.perf_counter() - started) * 1000, 1),
        "engine": "gemini" if settings.gemini_api_key else "heuristic",
    }


def ingest_institutions(db: Session, limit: int = 4) -> dict:
    """Scrape agency press pages for demographic releases (every 12 h).

    Portals are hostile to naive scrapers — any failure is audited and ignored,
    never fatal. BeautifulSoup pulls candidate anchors; the same extraction and
    verification gate as the RSS path then applies.
    """
    from urllib.parse import urljoin

    from bs4 import BeautifulSoup

    started = time.perf_counter()
    inserted = 0
    scanned = 0
    notes: list[str] = []

    for source in INSTITUTIONAL_SOURCES:
        try:
            response = httpx.get(
                source["url"],
                timeout=settings.news_fetch_timeout_seconds,
                headers={"User-Agent": "NaijaCensorBot/1.0 (+demographic research)"},
                follow_redirects=True,
            )
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")
            candidates = []
            for anchor in soup.find_all("a", href=True):
                headline = " ".join(anchor.get_text(" ", strip=True).split())
                if len(headline) < 35 or not RELEVANCE.search(headline):
                    continue
                link = urljoin(source["url"], anchor["href"])
                candidates.append((headline[:300], link))
                if len(candidates) >= limit:
                    break

            for headline, link in candidates:
                scanned += 1
                extraction = gemini_extract(headline, headline, link) or heuristic_extract(
                    headline, headline, link
                )
                if not extraction.is_relevant:
                    continue
                if _persist(
                    db,
                    headline=headline,
                    source_name=source["name"],
                    source_url=link,
                    published_at=None,
                    body=headline,
                    extraction=extraction,
                ):
                    inserted += 1
            db.commit()
            _record_sync(
                db,
                "Institutional portals",
                "ok",
                inserted,
                f"{source['agency']}: {len(candidates)} candidate releases",
                time.perf_counter() - started,
            )
            db.commit()
        except Exception as exc:
            db.rollback()
            notes.append(f"{source['agency']}: {type(exc).__name__}")
            _record_sync(
                db,
                "Institutional portals",
                "fallback",
                0,
                f"{source['agency']} unreachable ({type(exc).__name__}); press releases skipped",
                time.perf_counter() - started,
            )
            db.commit()

    return {"scanned": scanned, "inserted": inserted, "notes": notes}


def seed_fixtures(db: Session) -> int:
    """Install the bundled sample signals exactly once."""
    from ..seed_data import NEWS_FIXTURES

    inserted = 0
    for item in NEWS_FIXTURES:
        if db.scalars(
            select(DemographicNewsSignal).where(DemographicNewsSignal.source_url == item["source_url"])
        ).first():
            continue
        published = item.get("published_at")
        db.add(
            DemographicNewsSignal(
                headline=item["headline"],
                source_name=item["source_name"],
                source_url=item["source_url"],
                published_at=datetime.fromisoformat(published).replace(tzinfo=timezone.utc)
                if published
                else None,
                metric_category=item["metric_category"],
                agency=item["agency"],
                extracted_value=item["extracted_value"],
                ai_summary=item["ai_summary"],
                credibility_score=item["credibility_score"],
                is_verified=item["is_verified"],
                trust_tier=item["trust_tier"],
                extraction_engine="bundled-fixture",
            )
        )
        inserted += 1
    db.commit()
    return inserted
