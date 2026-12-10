"""APScheduler jobs for ETL + AI extraction (TAD §2.2).

In production this is the same code path a Celery beat schedule would call, so
`POST /api/v1/internal/sync` and the cron jobs stay behaviourally identical.
"""

from __future__ import annotations

import logging
import os
from datetime import datetime, timedelta, timezone

from apscheduler.schedulers.background import BackgroundScheduler

from .config import settings
from .db import SessionLocal
from .services import news, sources

log = logging.getLogger("naija.scheduler")
_scheduler: BackgroundScheduler | None = None


def _news_job() -> None:
    with SessionLocal() as db:
        report = news.ingest_news(db)
        log.info("news job: %s", report)


def _dataset_job() -> None:
    with SessionLocal() as db:
        report = sources.sync_datasets(db, actor="scheduler:datasets")
        log.info("dataset job: anchor=%s changed=%s", report["anchor_population"], report["anchor_changed"])


def start_scheduler() -> BackgroundScheduler | None:
    global _scheduler
    if os.getenv("NAIJA_DISABLE_JOBS") == "1" or not settings.enable_background_jobs:
        log.info("background jobs disabled")
        return None
    if _scheduler is not None:
        return _scheduler

    scheduler = BackgroundScheduler(timezone=timezone.utc, daemon=True)
    now = datetime.now(timezone.utc)
    scheduler.add_job(
        _news_job,
        "interval",
        hours=settings.news_sync_hours,
        id="news_ingest",
        next_run_time=now + timedelta(minutes=5),
        max_instances=1,
        coalesce=True,
    )
    scheduler.add_job(
        _dataset_job,
        "interval",
        days=settings.dataset_sync_days,
        id="dataset_sync",
        next_run_time=now + timedelta(minutes=10),
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()
    _scheduler = scheduler
    log.info("scheduler started (news every %sh, datasets every %sd)", settings.news_sync_hours, settings.dataset_sync_days)
    return scheduler


def shutdown_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
