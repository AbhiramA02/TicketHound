import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app, database_status


def test_health_is_demo_and_has_no_listings(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"data", "meta"}
    assert body["data"] == {"status": "ok", "database": "ok", "demo_mode": True}
    assert body["meta"]["data_status"] == "DEMO"
    assert body["meta"]["demo_mode"] is True
    assert "no ticket listings" in body["meta"]["warning"]
    assert "LIVE" not in response.text


def test_demo_mode_off_is_unavailable(client, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DEMO_MODE", "false")
    get_settings.cache_clear()
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["data"]["demo_mode"] is False
    assert body["meta"]["data_status"] == "UNAVAILABLE"
    assert "no live provider" in body["meta"]["warning"]
    assert "LIVE" not in response.text


def test_database_down_is_503():
    app.dependency_overrides[database_status] = lambda: "error"
    with TestClient(app) as test_client:
        response = test_client.get("/api/v1/health")
    app.dependency_overrides.clear()
    assert response.status_code == 503
    body = response.json()
    assert body["data"]["database"] == "error"
    assert body["data"]["status"] == "degraded"
    assert body["meta"]["data_status"] == "UNAVAILABLE"
    assert "Postgres" in body["meta"]["warning"]
