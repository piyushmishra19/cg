import pytest
from fastapi.testclient import TestClient

from main import app


def test_root():
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["success"] is True


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["service"] == "caregate-api"
    assert "database" in body["data"]


def test_app_imports():
    from app.models import User, Patient, Authorization  # noqa: F401
    from app.core.config import get_settings
    from app.core.security import hash_password, verify_password

    settings = get_settings()
    assert settings.JWT_ALGORITHM == "HS256"
    hashed = hash_password("demo1234")
    assert verify_password("demo1234", hashed)
