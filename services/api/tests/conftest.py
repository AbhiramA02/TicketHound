import os

os.environ["DEMO_MODE"] = "true"
os.environ["DATABASE_URL"] = "postgresql://tickethound:tickethound@localhost:5432/tickethound"

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app, database_status

get_settings.cache_clear()


@pytest.fixture(autouse=True)
def phase0_env(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DEMO_MODE", "true")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def client():
    app.dependency_overrides[database_status] = lambda: "ok"
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
