from app.models import AuditLog
from tests.conftest import auth_header, login


def test_ai_status_requires_auth(client):
    response = client.get("/api/ai/status")
    assert response.status_code == 401


def test_ai_status_authenticated(client):
    token = login(client, "doctor@caregate.demo")
    response = client.get("/api/ai/status", headers=auth_header(token))
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["advisory_only"] is True
    assert data["autonomous_decisions"] is False
    assert data["active_provider"] == "mock"


def _sarah_id(client, token: str) -> str:
    items = client.get("/api/patients", headers=auth_header(token)).json()["data"]["items"]
    return next(item["id"] for item in items if item["first_name"] == "Sarah")


def test_summarize_patient_and_audit(client, db_session):
    token = login(client, "doctor@caregate.demo")
    patient_id = _sarah_id(client, token)
    response = client.post(
        "/api/ai/summarize-patient",
        headers=auth_header(token),
        json={"patient_id": patient_id, "question": "Summarize this demo timeline"},
    )
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["audit_id"]
    assert data["sources"] or data["known_facts"]
    assert data["advisory_notice"]
    assert data["generated_response"]
    logs = db_session.query(AuditLog).filter(AuditLog.action == "AI_SUMMARIZE_PATIENT").all()
    assert logs
    assert logs[-1].entity_id == data["audit_id"]


def test_patient_can_summarize_own_record(client):
    token = login(client, "patient@caregate.demo")
    response = client.post("/api/ai/summarize-patient", headers=auth_header(token), json={})
    assert response.status_code == 200, response.text
    assert response.json()["data"]["known_facts"]


def test_lab_cannot_use_diagnostic_assistant(client):
    token = login(client, "lab@caregate.demo")
    response = client.post(
        "/api/ai/diagnostic-assistant",
        headers=auth_header(token),
        json={"question": "Review the CBC"},
    )
    assert response.status_code == 403


def test_patient_cannot_use_retrieve(client):
    token = login(client, "patient@caregate.demo")
    response = client.post(
        "/api/ai/retrieve",
        headers=auth_header(token),
        json={"query": "CBC"},
    )
    assert response.status_code == 403


def test_diagnostic_assistant_with_demo_documents(client):
    token = login(client, "doctor@caregate.demo")
    patient_id = _sarah_id(client, token)
    orders = client.get("/api/diagnostic-orders", headers=auth_header(token)).json()["data"]["items"]
    order_id = orders[0]["id"]
    response = client.post(
        "/api/ai/diagnostic-assistant",
        headers=auth_header(token),
        json={
            "question": "What findings are in the demo report? Do not diagnose.",
            "patient_id": patient_id,
            "diagnostic_order_id": order_id,
        },
    )
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["findings"] is not None
    assert data["follow_up_questions"]
    assert "diagnosis:" not in data["generated_response"].lower()


def test_authorization_assistant_permissions(client):
    provider = login(client, "doctor@caregate.demo")
    auths = client.get("/api/authorizations", headers=auth_header(provider)).json()["data"]["items"]
    auth_id = auths[0]["id"]

    unauth = client.post("/api/ai/prior-authorization-assistant", json={"authorization_id": auth_id})
    assert unauth.status_code == 401

    lab = login(client, "lab@caregate.demo")
    forbidden = client.post(
        "/api/ai/prior-authorization-assistant",
        headers=auth_header(lab),
        json={"authorization_id": auth_id},
    )
    assert forbidden.status_code == 403

    ok = client.post(
        "/api/ai/prior-authorization-assistant",
        headers=auth_header(provider),
        json={"authorization_id": auth_id, "question": "List missing evidence. Do not approve."},
    )
    assert ok.status_code == 200, ok.text
    body = ok.json()["data"]
    assert body["decision"] is None
    assert body["evidence_found"] is not None
    assert body["questions_for_provider"]

    insurer = login(client, "insurer@caregate.demo")
    insurer_ok = client.post(
        "/api/ai/prior-authorization-assistant",
        headers=auth_header(insurer),
        json={"authorization_id": auth_id},
    )
    assert insurer_ok.status_code == 200, insurer_ok.text


def test_retrieve_invalid_document(client):
    token = login(client, "admin@caregate.demo")
    response = client.post(
        "/api/ai/retrieve",
        headers=auth_header(token),
        json={"query": "anything", "documents": [{"title": "empty", "content": "   "}]},
    )
    assert response.status_code == 400


def test_retrieve_demo_corpus(client):
    token = login(client, "admin@caregate.demo")
    response = client.post(
        "/api/ai/retrieve",
        headers=auth_header(token),
        json={
            "query": "hemoglobin within normal limits",
            "documents": [
                {
                    "title": "Demo CBC",
                    "content": "Hemoglobin 13.8 g/dL. All values within normal limits (demo).",
                }
            ],
        },
    )
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["sources"]
    assert data["sources"][0]["title"] == "Demo CBC"
