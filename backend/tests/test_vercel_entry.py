"""Vercel serverless deployment contract.

Vercel's FastAPI preset serves the ASGI app from ``api/index.py`` and routes every
request to it with the original path. A catch-all rewrite breaks that: since 2026
internal rewrites are routed by their *destination* path, so ``/api/v1/...`` would
arrive at FastAPI as ``/api/index`` and 404. These tests keep the entry point and
the (absent) rewrite honest.
"""

from __future__ import annotations

import importlib
import json
from pathlib import Path

from fastapi import FastAPI

BACKEND_ROOT = Path(__file__).resolve().parent.parent


def test_entry_point_exports_the_same_asgi_app():
    module = importlib.import_module("api.index")
    from app.main import app as application

    assert isinstance(module.app, FastAPI)
    assert module.app is application


def test_vercel_config_has_no_catch_all_rewrite():
    config = json.loads((BACKEND_ROOT / "vercel.json").read_text())
    assert "rewrites" not in config, "a catch-all rewrite misroutes FastAPI on Vercel"
    assert "api/index.py" in config["functions"]
    assert config["functions"]["api/index.py"]["maxDuration"] >= 10


def test_vercel_defaults_are_serverless_safe():
    from app.config import default_database_url

    url = default_database_url(on_vercel=True)
    assert url == "sqlite:////tmp/naija_censor.db"
    assert default_database_url(on_vercel=False).endswith("naija_censor.db")


def test_deployed_paths_are_served_unmodified(client):
    """Every public path must work as-is — no /api/index prefixing."""
    live = client.get("/api/v1/population/live")
    assert live.status_code == 200
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/data/provenance").status_code == 200
    assert client.get("/api/openapi.json").status_code == 200
