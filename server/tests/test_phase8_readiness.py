from datetime import datetime, timedelta, timezone

import pytest
from jose import jwt

from app.ai.extraction import extract_text, process_document
from app.ai.providers import MockLLMProvider, get_llm_provider
from app.ai.vector_store import PGVECTOR_ENABLED, VECTOR_BACKEND, get_ephemeral_vector_store
from app.core.config import Settings, WEAK_JWT_SECRETS, assert_settings_safe
from app.core.security import decode_access_token
from tests.conftest import auth_header, login


def test_production_rejects_weak_jwt():
    settings = Settings(
        ENVIRONMENT="production",
        JWT_SECRET="change-this-to-a-secure-random-string-in-production",
        DATABASE_URL="postgresql://postgres:postgres@localhost:5432/caregate",
        CLIENT_URL="https://caregate.example",
    )
    with pytest.raises(RuntimeError, match="JWT_SECRET"):
        assert_settings_safe(settings)


def test_production_accepts_strong_jwt():
    settings = Settings(
        ENVIRONMENT="production",
        JWT_SECRET="a-sufficiently-long-production-secret-value",
        DATABASE_URL="postgresql://postgres:postgres@localhost:5432/caregate",
        CLIENT_URL="https://caregate.example",
        CORS_ORIGINS="https://caregate.example",
        DEBUG=True,
    )
    assert_settings_safe(settings)
    assert settings.fastapi_debug() is False
    origins = settings.cors_origin_list()
    assert "https://caregate.example" in origins
    assert "http://localhost:5173" not in origins
    assert "*" not in origins


def test_development_cors_includes_localhost():
    settings = Settings(ENVIRONMENT="development", CLIENT_URL="http://localhost:5173")
    origins = settings.cors_origin_list()
    assert "http://localhost:5173" in origins
    assert "*" not in origins
    assert settings.JWT_SECRET in WEAK_JWT_SECRETS or len(settings.JWT_SECRET) >= 8


def test_expired_and_invalid_tokens_are_rejected(client):
    settings = Settings()
    expired = jwt.encode(
        {
            "sub": "00000000-0000-0000-0000-000000000001",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
        },
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )
    with pytest.raises(ValueError, match="Invalid or expired"):
        decode_access_token(expired)

    response = client.get("/api/auth/me", headers=auth_header("not-a-jwt"))
    assert response.status_code == 401
    expired_me = client.get("/api/auth/me", headers=auth_header(expired))
    assert expired_me.status_code == 401


def test_role_check_and_logout_are_client_session(client):
    patient = login(client, "patient@caregate.demo")
    forbidden = client.get("/api/audit-logs", headers=auth_header(patient))
    assert forbidden.status_code == 403
    me = client.get("/api/auth/me", headers=auth_header(patient))
    assert me.status_code == 200


def test_pdf_and_malformed_document_extraction():
    pdf = b"%PDF-1.4\nBT /F1 12 Tf (Hemoglobin demo within normal limits) Tj ET"
    text = extract_text(pdf)
    assert "Hemoglobin" in text
    assert extract_text(b"") == ""
    assert extract_text(b"\xff\xd8\xff\x00jpeg-bytes") == ""
    assert process_document(b"\x00\x01\x02", title="bin", source_type="note")[1] == []
    assert process_document("", title="empty", source_type="note")[1] == []
    _text, chunks = process_document({"summary": "CBC demo"}, title="CBC", source_type="report")
    assert chunks and chunks[0].metadata["title"] == "CBC"


def test_vector_store_abstraction_and_mock_llm():
    assert PGVECTOR_ENABLED is False
    assert VECTOR_BACKEND == "sqlalchemy_json_cosine"
    store = get_ephemeral_vector_store()
    assert hasattr(store, "search")
    provider = get_llm_provider()
    assert isinstance(provider, MockLLMProvider)
    assert "Insufficient evidence" in provider.generate("No context here")


def test_ai_status_does_not_expose_secrets(client):
    token = login(client, "admin@caregate.demo")
    data = client.get("/api/ai/status", headers=auth_header(token)).json()["data"]
    blob = str(data).lower()
    assert "sk-" not in blob
    assert isinstance(data["api_key_configured"], bool)
    assert data["vector_store"] == VECTOR_BACKEND
    assert data["pgvector"] is False
