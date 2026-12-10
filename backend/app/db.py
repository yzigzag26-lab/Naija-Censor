"""Database + cache plumbing.

SQLite is the zero-configuration default; set DATABASE_URL to a PostgreSQL DSN
(Supabase, Neon, RDS, ...) for production. Redis is optional and transparently
degrades to a process-local TTL cache so the preview environment needs no
external services.
"""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Iterator
from typing import Any

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import settings


class Base(DeclarativeBase):
    pass


_kwargs: dict[str, Any] = {"pool_pre_ping": True, "future": True}
if settings.is_sqlite:
    _kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(settings.database_url, **_kwargs)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class TTLCache:
    """Redis if configured and reachable, otherwise an in-process dict."""

    def __init__(self, ttl: int = 30) -> None:
        self.ttl = ttl
        self._store: dict[str, tuple[float, str]] = {}
        self._lock = threading.Lock()
        self._redis = None
        if settings.redis_url:
            try:  # pragma: no cover - depends on deployment
                import redis  # type: ignore

                self._redis = redis.Redis.from_url(settings.redis_url, decode_responses=True)
                self._redis.ping()
            except Exception:
                self._redis = None

    @property
    def backend(self) -> str:
        return "redis" if self._redis is not None else "in-process-ttl"

    def get(self, key: str) -> Any | None:
        if self._redis is not None:
            try:
                raw = self._redis.get(key)
            except Exception:
                raw = None
            return json.loads(raw) if raw else None
        with self._lock:
            hit = self._store.get(key)
            if not hit:
                return None
            expires, raw = hit
            if expires < time.time():
                self._store.pop(key, None)
                return None
            return json.loads(raw)

    def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        raw = json.dumps(value, default=str)
        ttl = ttl or self.ttl
        if self._redis is not None:
            try:
                self._redis.set(key, raw, ex=ttl)
                return
            except Exception:
                pass
        with self._lock:
            self._store[key] = (time.time() + ttl, raw)

    def invalidate(self, *keys: str) -> None:
        if self._redis is not None:
            try:
                if keys:
                    self._redis.delete(*keys)
                return
            except Exception:
                pass
        with self._lock:
            for key in keys:
                self._store.pop(key, None)
            if not keys:
                self._store.clear()


cache = TTLCache(settings.cache_ttl_seconds)


# Additive-only migrations so a database created by an earlier release keeps
# working when new calibration columns appear. No destructive DDL, ever.
_ADDITIVE_COLUMNS: dict[str, dict[str, str]] = {
    "model_parameters": {
        "ci_low": "BIGINT",
        "ci_high": "BIGINT",
        "ci_level": "FLOAT DEFAULT 0.95",
        "data_vintage": "VARCHAR(40)",
    },
    "state_demographics": {
        "projection_2022_population": "BIGINT",
        "growth_source": "VARCHAR(160)",
    },
}


def _apply_additive_migrations() -> None:
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    with engine.begin() as connection:
        for table, columns in _ADDITIVE_COLUMNS.items():
            if table not in tables:
                continue
            existing = {column["name"] for column in inspector.get_columns(table)}
            for name, ddl in columns.items():
                if name not in existing:
                    connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))


def init_db() -> None:
    from . import models  # noqa: F401  (register tables)

    Base.metadata.create_all(bind=engine)
    _apply_additive_migrations()
