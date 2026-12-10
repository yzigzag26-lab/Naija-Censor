"""Runtime configuration.

Everything is environment-driven so the same image runs locally on SQLite and in
production against PostgreSQL + Redis (Supabase, Render, Cloud Run, ...).
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
try:  # the bundle is read-only on serverless platforms
    DATA_DIR.mkdir(parents=True, exist_ok=True)
except OSError:  # pragma: no cover - depends on the host filesystem
    pass

# Vercel sets VERCEL=1 for both the build and every function invocation.
# Serverless filesystems are read-only except /tmp, and a background scheduler
# cannot outlive a request, so the defaults change there — explicitly, in code,
# rather than depending on someone remembering to set two env vars.
IS_VERCEL = bool(os.environ.get("VERCEL"))


def default_database_url(on_vercel: bool = IS_VERCEL) -> str:
    """SQLite path that is writable in the intended environment."""
    if on_vercel:
        return "sqlite:////tmp/naija_censor.db"
    return f"sqlite:///{DATA_DIR / 'naija_censor.db'}"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Nigeria Live Demographic Intelligence Engine"
    environment: str = "development"
    debug: bool = True

    # --- Persistence -------------------------------------------------------
    # e.g. postgresql+psycopg://user:pass@db.supabase.co:5432/postgres
    database_url: str = default_database_url()
    # Optional Redis (cache + Celery broker). Falls back to an in-process TTL cache.
    redis_url: str | None = None
    cache_ttl_seconds: int = 30

    # --- AI layer ----------------------------------------------------------
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"
    gemini_endpoint: str = "https://generativelanguage.googleapis.com/v1beta/models"
    ai_min_credibility: float = 0.55

    # --- Ingestion ---------------------------------------------------------
    http_timeout_seconds: float = 8.0
    news_fetch_timeout_seconds: float = 4.5
    # APScheduler cannot run inside a serverless function.
    enable_background_jobs: bool = not IS_VERCEL
    news_sync_hours: int = 6
    institutional_sync_hours: int = 12
    dataset_sync_days: int = 30
    max_news_items_per_run: int = 30

    # Guardianship of the ticker: an automated sync may never move the anchor by
    # more than this fraction without human approval.
    max_auto_anchor_drift: float = 0.05

    # --- Security ----------------------------------------------------------
    admin_token: str = "dev-admin-token"
    require_admin_token: bool = False
    allowed_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    @property
    def origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
