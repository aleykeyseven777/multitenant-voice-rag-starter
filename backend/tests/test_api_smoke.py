"""Smoke tests for FastAPI starter endpoints."""
from fastapi.testclient import TestClient
from app.main import app


def test_health_endpoint() -> None:
    client = TestClient(app)
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["ok"] is True


def test_speech_format_endpoint() -> None:
    client = TestClient(app)
    res = client.get("/api/speech/format", params={"text": "8.50 Euro"})
    assert res.status_code == 200
    assert "spoken" in res.json()
