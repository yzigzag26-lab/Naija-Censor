"""Vercel Python entry point.

Vercel's FastAPI preset looks for an ASGI ``app`` at ``api/index.py`` and routes
every request to it *with the original path intact*. Do not add a catch-all
rewrite in ``vercel.json``: since 2026 Vercel routes internal rewrites by their
destination path, which turns every request into ``/api/index`` and 404s the
whole API.

The function boots the same FastAPI app as the Docker image. On Vercel the
database defaults to ``/tmp`` (the only writable path) and APScheduler is off —
see ``app/config.py``.
"""

from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:  # the project root is not always importable as-is
    sys.path.insert(0, ROOT)

from app.main import app  # noqa: E402

__all__ = ["app"]
