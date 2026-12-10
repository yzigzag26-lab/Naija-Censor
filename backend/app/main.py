"""FastAPI entrypoint — Nigeria Live Demographic Intelligence Engine."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import __version__
from .config import settings
from .routers import internal, news, population
from .scheduler import shutdown_scheduler, start_scheduler
from .seed import bootstrap

logging.basicConfig(
    level=logging.INFO if not settings.debug else logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("naija")


@asynccontextmanager
async def lifespan(app: FastAPI):
    bootstrap()
    log.info("startup complete — sqlite=%s cache=%s", settings.is_sqlite, "n/a")
    start_scheduler()
    try:
        yield
    finally:
        shutdown_scheduler()


app = FastAPI(
    title=settings.app_name,
    version=__version__,
    description=(
        "Weighted-ensemble population intelligence for the Federal Republic of Nigeria. "
        "FR-01…FR-06: synchronized live ticker, vital dynamics, ensemble calibration, "
        "AI news ingestion, 36-state explorer and methodology transparency."
    ),
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins,
    allow_origin_regex=r"https://.*\.e2b\.app",
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

API = "/api/v1"
app.include_router(population.router, prefix=API)
app.include_router(news.router, prefix=API)
app.include_router(internal.router, prefix=API)


@app.get("/", include_in_schema=False)
def index() -> JSONResponse:
    return JSONResponse(
        {
            "service": settings.app_name,
            "version": __version__,
            "server_utc": datetime.now(timezone.utc).isoformat(),
            "docs": "/api/docs",
            "endpoints": {
                "live": f"{API}/population/live",
                "states": f"{API}/population/states",
                "zones": f"{API}/population/zones",
                "news": f"{API}/news/verified",
                "methodology": f"{API}/methodology",
                "provenance": f"{API}/data/provenance",
                "health": f"{API}/health",
            },
        }
    )
