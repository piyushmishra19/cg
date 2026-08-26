from datetime import datetime, timedelta, timezone
from uuid import UUID

from app.models import DiagnosticOrder
from tests.conftest import auth_header, login


def _sarah_patient_id(client, provider_token: str) -> str:
    response = client.get("/api/patients", headers=auth_header(provider_token))
    assert response.status_code == 200, response.text
    items = response.json()["data"]["items"]
    sarah = next(p for p in items if p["first_name"] == "Sarah")
    return sarah["id"]


def _create_order(client, provider_token: str, patient_id: str):
    response = client.post(
        "/api/diagnostic-orders",
        headers=auth_header(provider_token),
        json={
            "patient_id": patient_id,
            "priority": "NORMAL",
            "notes": "Phase 4 workflow test",
            "tests": [
                {"test_name": "Complete Blood Count", "test_code": "CBC"},
                {"test_name": "Lipid Panel", "test_code": "LIPID"},
            ],
        },
    )
    return response


def test_provider_creates_order_with_multiple_tests_and_qr(client):
    provider_token = login(client, "doctor@caregate.demo")
    patient_id = _sarah_patient_id(client, provider_token)
    response = _create_order(client, provider_token, patient_id)
    assert response.status_code == 201, response.text
    order = response.json()["data"]
    assert order["order_number"]
    assert order["qr_token"]
    assert order["qr_expires_at"]
    assert len(order["tests"]) == 2
    assert {t["status"] for t in order["tests"]} == {"ORDERED"}


def test_valid_token_check_in_and_invalid_token_rejected(client):
    provider_token = login(client, "doctor@caregate.demo")
    patient_id = _sarah_patient_id(client, provider_token)
    order = _create_order(client, provider_token, patient_id).json()["data"]
    lab_token = login(client, "lab@caregate.demo")

    lookup = client.get(
        f"/api/diagnostic-orders/by-qr/{order['qr_token']}",
        headers=auth_header(lab_token),
    )
    assert lookup.status_code == 200
    assert lookup.json()["data"]["patient_id"] == patient_id

    checkin = client.post(
        f"/api/diagnostic-orders/by-qr/{order['qr_token']}/check-in",
        headers=auth_header(lab_token),
    )
    assert checkin.status_code == 200
    assert checkin.json()["data"]["checked_in_at"] is not None
    assert {t["status"] for t in checkin.json()["data"]["tests"]} == {"CHECKED_IN"}

    invalid = client.post(
        "/api/diagnostic-orders/by-qr/not-a-real-token/check-in",
        headers=auth_header(lab_token),
    )
    assert invalid.status_code == 404


def test_expired_token_is_rejected(client, db_session):
    provider_token = login(client, "doctor@caregate.demo")
    patient_id = _sarah_patient_id(client, provider_token)
    order = _create_order(client, provider_token, patient_id).json()["data"]
    row = db_session.query(DiagnosticOrder).filter(DiagnosticOrder.id == UUID(order["id"])).one()
    row.qr_expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
    db_session.commit()

    lab_token = login(client, "lab@caregate.demo")
    expired = client.post(
        f"/api/diagnostic-orders/by-qr/{order['qr_token']}/check-in",
        headers=auth_header(lab_token),
    )
    assert expired.status_code == 410


def test_unauthorized_role_rejected(client):
    provider_token = login(client, "doctor@caregate.demo")
    patient_id = _sarah_patient_id(client, provider_token)
    order = _create_order(client, provider_token, patient_id).json()["data"]

    patient_token = login(client, "patient@caregate.demo")
    patient_checkin = client.post(
        f"/api/diagnostic-orders/by-qr/{order['qr_token']}/check-in",
        headers=auth_header(patient_token),
    )
    assert patient_checkin.status_code == 403

    insurer_token = login(client, "insurer@caregate.demo")
    insurer_create = client.post(
        "/api/diagnostic-orders",
        headers=auth_header(insurer_token),
        json={"patient_id": patient_id, "tests": [{"test_name": "CBC"}]},
    )
    assert insurer_create.status_code == 403


def test_lab_status_updates_and_invalid_transition(client):
    provider_token = login(client, "doctor@caregate.demo")
    patient_id = _sarah_patient_id(client, provider_token)
    order = _create_order(client, provider_token, patient_id).json()["data"]
    test_id = order["tests"][0]["id"]
    lab_token = login(client, "lab@caregate.demo")

    skip = client.patch(
        f"/api/diagnostic-tests/{test_id}/status",
        headers=auth_header(lab_token),
        json={"status": "COMPLETED"},
    )
    assert skip.status_code == 400

    client.post(
        f"/api/diagnostic-orders/by-qr/{order['qr_token']}/check-in",
        headers=auth_header(lab_token),
    )
    progress = client.patch(
        f"/api/diagnostic-tests/{test_id}/status",
        headers=auth_header(lab_token),
        json={"status": "IN_PROGRESS"},
    )
    assert progress.status_code == 200
    assert progress.json()["data"]["status"] == "IN_PROGRESS"

    complete = client.patch(
        f"/api/diagnostic-tests/{test_id}/status",
        headers=auth_header(lab_token),
        json={"status": "COMPLETED"},
    )
    assert complete.status_code == 200
    assert complete.json()["data"]["status"] == "COMPLETED"


def test_report_upload_association_and_access_control(client):
    provider_token = login(client, "doctor@caregate.demo")
    patient_id = _sarah_patient_id(client, provider_token)
    order = _create_order(client, provider_token, patient_id).json()["data"]
    test_id = order["tests"][0]["id"]
    lab_token = login(client, "lab@caregate.demo")
    client.post(
        f"/api/diagnostic-orders/by-qr/{order['qr_token']}/check-in",
        headers=auth_header(lab_token),
    )
    client.patch(
        f"/api/diagnostic-tests/{test_id}/status",
        headers=auth_header(lab_token),
        json={"status": "IN_PROGRESS"},
    )
    client.patch(
        f"/api/diagnostic-tests/{test_id}/status",
        headers=auth_header(lab_token),
        json={"status": "COMPLETED"},
    )

    upload = client.post(
        f"/api/diagnostic-tests/{test_id}/report",
        headers=auth_header(lab_token),
        files={"file": ("cbc_report.pdf", b"%PDF-1.4 demo report", "application/pdf")},
    )
    assert upload.status_code == 201, upload.text
    report = upload.json()["data"]
    assert report["diagnostic_test_id"] == test_id
    assert report["patient_id"] == patient_id
    assert report["file_name"].endswith(".pdf")

    provider_get = client.get(f"/api/reports/{report['id']}", headers=auth_header(provider_token))
    assert provider_get.status_code == 200
    assert provider_get.json()["data"]["id"] == report["id"]

    patient_token = login(client, "patient@caregate.demo")
    patient_get = client.get(f"/api/reports/{report['id']}", headers=auth_header(patient_token))
    assert patient_get.status_code == 200

    other_token = login(client, "emily.watson@caregate.demo")
    other_get = client.get(f"/api/reports/{report['id']}", headers=auth_header(other_token))
    assert other_get.status_code == 403


def test_audit_log_and_notification_created(client):
    provider_token = login(client, "doctor@caregate.demo")
    patient_id = _sarah_patient_id(client, provider_token)
    order = _create_order(client, provider_token, patient_id).json()["data"]

    admin_token = login(client, "admin@caregate.demo")
    logs = client.get("/api/audit-logs", headers=auth_header(admin_token))
    assert logs.status_code == 200
    actions = [item["action"] for item in logs.json()["data"]["items"]]
    assert "CREATE" in actions
    assert any(item.get("entity_id") == order["id"] for item in logs.json()["data"]["items"])

    patient_token = login(client, "patient@caregate.demo")
    notes = client.get("/api/notifications", headers=auth_header(patient_token))
    assert notes.status_code == 200
    titles = [item["title"] for item in notes.json()["data"]["items"]]
    assert "Tests ordered" in titles
