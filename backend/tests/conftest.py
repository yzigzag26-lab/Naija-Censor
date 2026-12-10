"""Test configuration: a throwaway SQLite database per session, background
jobs disabled, and the backend package importable without installation."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_ROOT))

TMP_DB = Path(tempfile.mkdtemp(prefix="naijacensor-tests-")) / "test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TMP_DB}"
os.environ["NAIJA_DISABLE_JOBS"] = "1"
os.environ["ENABLE_BACKGROUND_JOBS"] = "false"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client() -> TestClient:
    with TestClient(app) as test_client:
        yield test_client
