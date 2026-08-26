from tests.conftest import auth_header, login


def _sarah_patient_id(client, provider_token: str) -> str:
    response = client.get("/api/patients", headers=auth_header(provider_token))
    assert response.status_code == 200, response.text
    items = response.json()["data"]["items"]
    return next(p["id"] for p in items if p["first_name"] == "Sarah")


def _create_draft(client, provider_token: str, patient_id: str, notes: str | None = "Persistent back pain after conservative care (demo)."):
    body = {
        "patient_id": patient_id,
        "procedure": "MRI Lumbar Spine",
        "priority": "NORMAL",
        "estimated_cost": 2400,
    }
    if notes is not None:
        body["clinical_notes"] = notes
    return client.post("/api/authorizations", headers=auth_header(provider_token), json=body)


def test_provider_creates_and_submits_authorization(client):
    provider_token = login(client, "doctor@caregate.demo")
    patient_id = _sarah_patient_id(client, provider_token)
    created = _create_draft(client, provider_token, patient_id)
    assert created.status_code == 201, created.text
    auth = created.json()["data"]
    assert auth["status"] == "DRAFT"
    assert auth["authorization_number"]

    report_id = client.get("/api/reports", headers=auth_header(provider_token)).json()["data"]["items"][0]["id"]
    evidence = client.post(
        f"/api/authorizations/{auth['id']}/evidence",
        headers=auth_header(provider_token),
        json={
            "evidence_type": "REPORT",
            "description": "CBC results supporting clinical need (demo).",
            "report_id": report_id,
        },
    )
    assert evidence.status_code == 200, evidence.text
    assert len(evidence.json()["data"]["evidence"]) >= 1

    submitted = client.post(f"/api/authorizations/{auth['id']}/submit", headers=auth_header(provider_token))
    assert submitted.status_code == 200, submitted.text
    assert submitted.json()["data"]["status"] == "SUBMITTED"
    assert submitted.json()["data"]["submitted_at"]


def test_invalid_draft_cannot_be_submitted(client):
    provider_token = login(client, "doctor@caregate.demo")
    patient_id = _sarah_patient_id(client, provider_token)
    created = _create_draft(client, provider_token, patient_id, notes=None)
    assert created.status_code == 201
    auth_id = created.json()["data"]["id"]
    failed = client.post(f"/api/authorizations/{auth_id}/submit", headers=auth_header(provider_token))
    assert failed.status_code == 400


def test_insurer_review_approve_deny_and_request_info(client):
    provider_token = login(client, "doctor@caregate.demo")
    patient_id = _sarah_patient_id(client, provider_token)
    auth_id = _create_draft(client, provider_token, patient_id).json()["data"]["id"]
    client.post(f"/api/authorizations/{auth_id}/submit", headers=auth_header(provider_token))

    insurer_token = login(client, "insurer@caregate.demo")
    queue = client.get("/api/insurer/authorizations", headers=auth_header(insurer_token))
    assert queue.status_code == 200
    ids = [item["id"] for item in queue.json()["data"]["items"]]
    assert auth_id in ids

    review = client.post(f"/api/insurer/authorizations/{auth_id}/review", headers=auth_header(insurer_token))
    assert review.status_code == 200
    assert review.json()["data"]["status"] == "UNDER_REVIEW"

    approved = client.post(
        f"/api/insurer/authorizations/{auth_id}/approve",
        headers=auth_header(insurer_token),
        json={"notes": "Meets medical necessity (demo)."},
    )
    assert approved.status_code == 200
    assert approved.json()["data"]["status"] == "APPROVED"

    deny_id = _create_draft(client, provider_token, patient_id).json()["data"]["id"]
    client.post(f"/api/authorizations/{deny_id}/submit", headers=auth_header(provider_token))
    denied_empty = client.post(
        f"/api/insurer/authorizations/{deny_id}/deny",
        headers=auth_header(insurer_token),
        json={"reason": ""},
    )
    assert denied_empty.status_code == 422
    denied = client.post(
        f"/api/insurer/authorizations/{deny_id}/deny",
        headers=auth_header(insurer_token),
        json={"reason": "Does not meet criteria (demo)."},
    )
    assert denied.status_code == 200
    assert denied.json()["data"]["status"] == "DENIED"

    info_id = _create_draft(client, provider_token, patient_id).json()["data"]["id"]
    client.post(f"/api/authorizations/{info_id}/submit", headers=auth_header(provider_token))
    missing_message = client.post(
        f"/api/insurer/authorizations/{info_id}/request-info",
        headers=auth_header(insurer_token),
        json={"message": ""},
    )
    assert missing_message.status_code == 422
    requested = client.post(
        f"/api/insurer/authorizations/{info_id}/request-info",
        headers=auth_header(insurer_token),
        json={"message": "Please attach the latest MRI report (demo)."},
    )
    assert requested.status_code == 200
    assert requested.json()["data"]["status"] == "DOCUMENTATION_REQUIRED"


def test_invalid_state_transition_rejected(client):
    provider_token = login(client, "doctor@caregate.demo")
    patient_id = _sarah_patient_id(client, provider_token)
    auth_id = _create_draft(client, provider_token, patient_id).json()["data"]["id"]
    client.post(f"/api/authorizations/{auth_id}/submit", headers=auth_header(provider_token))
    insurer_token = login(client, "insurer@caregate.demo")
    client.post(
        f"/api/insurer/authorizations/{auth_id}/approve",
        headers=auth_header(insurer_token),
        json={"notes": "Approved (demo)."},
    )
    denied = client.post(
        f"/api/insurer/authorizations/{auth_id}/deny",
        headers=auth_header(insurer_token),
        json={"reason": "Trying to reverse approval (demo)."},
    )
    assert denied.status_code == 400


def test_patient_and_provider_isolation(client):
    provider_token = login(client, "doctor@caregate.demo")
    patient_id = _sarah_patient_id(client, provider_token)
    auth_id = _create_draft(client, provider_token, patient_id).json()["data"]["id"]
    client.post(f"/api/authorizations/{auth_id}/submit", headers=auth_header(provider_token))

    patient_token = login(client, "patient@caregate.demo")
    own = client.get(f"/api/authorizations/{auth_id}", headers=auth_header(patient_token))
    assert own.status_code == 200

    other_token = login(client, "emily.watson@caregate.demo")
    other = client.get(f"/api/authorizations/{auth_id}", headers=auth_header(other_token))
    assert other.status_code == 403

    register = client.post(
        "/api/auth/register",
        json={
            "email": "other.doctor@caregate.demo",
            "password": "Demo12345",
            "first_name": "Other",
            "last_name": "Physician",
            "role": "DOCTOR",
        },
    )
    assert register.status_code == 200, register.text
    unrelated_token = register.json()["data"]["token"]
    unrelated = client.get(f"/api/authorizations/{auth_id}", headers=auth_header(unrelated_token))
    assert unrelated.status_code == 403


def test_notifications_and_audit_logs(client):
    provider_token = login(client, "doctor@caregate.demo")
    patient_id = _sarah_patient_id(client, provider_token)
    auth_id = _create_draft(client, provider_token, patient_id).json()["data"]["id"]
    client.post(f"/api/authorizations/{auth_id}/submit", headers=auth_header(provider_token))
    insurer_token = login(client, "insurer@caregate.demo")
    client.post(
        f"/api/insurer/authorizations/{auth_id}/approve",
        headers=auth_header(insurer_token),
        json={"notes": "Approved for audit test (demo)."},
    )

    insurer_notes = client.get("/api/notifications", headers=auth_header(insurer_token))
    assert any("submitted" in (n.get("title") or "").lower() for n in insurer_notes.json()["data"]["items"])

    patient_token = login(client, "patient@caregate.demo")
    patient_notes = client.get("/api/notifications", headers=auth_header(patient_token))
    assert any("approved" in (n.get("title") or "").lower() for n in patient_notes.json()["data"]["items"])

    admin_token = login(client, "admin@caregate.demo")
    logs = client.get("/api/audit-logs", headers=auth_header(admin_token))
    actions = [item["action"] for item in logs.json()["data"]["items"]]
    assert "AUTHORIZATION_CREATED" in actions
    assert "AUTHORIZATION_SUBMITTED" in actions
    assert "AUTHORIZATION_APPROVED" in actions
