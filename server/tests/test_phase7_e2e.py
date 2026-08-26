from tests.conftest import auth_header, login


def test_phase7_order_report_authorization_notification_audit(client):
    provider = login(client, "doctor@caregate.demo")
    lab = login(client, "lab@caregate.demo")
    insurer = login(client, "insurer@caregate.demo")
    patient = login(client, "patient@caregate.demo")
    admin = login(client, "admin@caregate.demo")

    patients = client.get("/api/patients", headers=auth_header(provider)).json()["data"]["items"]
    patient_id = next(item["id"] for item in patients if item["first_name"] == "Sarah")

    created = client.post(
        "/api/diagnostic-orders",
        headers=auth_header(provider),
        json={
            "patient_id": patient_id,
            "priority": "NORMAL",
            "notes": "Phase 7 e2e",
            "tests": [{"test_name": "Complete Blood Count", "test_code": "CBC"}],
        },
    )
    assert created.status_code == 201, created.text
    order = created.json()["data"]
    test_id = order["tests"][0]["id"]

    checkin = client.post(
        f"/api/diagnostic-orders/by-qr/{order['qr_token']}/check-in",
        headers=auth_header(lab),
    )
    assert checkin.status_code == 200
    assert client.patch(
        f"/api/diagnostic-tests/{test_id}/status",
        headers=auth_header(lab),
        json={"status": "IN_PROGRESS"},
    ).status_code == 200
    assert client.patch(
        f"/api/diagnostic-tests/{test_id}/status",
        headers=auth_header(lab),
        json={"status": "COMPLETED"},
    ).status_code == 200
    upload = client.post(
        f"/api/diagnostic-tests/{test_id}/report",
        headers=auth_header(lab),
        files={"file": ("phase7.pdf", b"%PDF-1.4 e2e", "application/pdf")},
    )
    assert upload.status_code == 201, upload.text
    report_id = upload.json()["data"]["id"]
    assert client.get(f"/api/reports/{report_id}", headers=auth_header(provider)).status_code == 200

    auth = client.post(
        "/api/authorizations",
        headers=auth_header(provider),
        json={
            "patient_id": patient_id,
            "procedure": "MRI Lumbar Spine",
            "clinical_notes": "Persistent symptoms after conservative care (demo).",
            "estimated_cost": 2400,
        },
    )
    assert auth.status_code == 201, auth.text
    auth_id = auth.json()["data"]["id"]
    evidence = client.post(
        f"/api/authorizations/{auth_id}/evidence",
        headers=auth_header(provider),
        json={"evidence_type": "REPORT", "description": "CBC report (demo).", "report_id": report_id},
    )
    assert evidence.status_code == 200
    assert client.post(f"/api/authorizations/{auth_id}/submit", headers=auth_header(provider)).status_code == 200
    assert client.post(f"/api/insurer/authorizations/{auth_id}/review", headers=auth_header(insurer)).status_code == 200
    decided = client.post(
        f"/api/insurer/authorizations/{auth_id}/approve",
        headers=auth_header(insurer),
        json={"notes": "Meets medical necessity (demo)."},
    )
    assert decided.status_code == 200
    assert decided.json()["data"]["status"] == "APPROVED"

    patient_view = client.get(f"/api/authorizations/{auth_id}", headers=auth_header(patient))
    assert patient_view.status_code == 200
    assert patient_view.json()["data"]["status"] == "APPROVED"

    notes = client.get("/api/notifications", headers=auth_header(patient)).json()["data"]["items"]
    titles = {item["title"] for item in notes}
    assert "Tests ordered" in titles
    assert "Authorization approved" in titles

    logs = client.get("/api/audit-logs", headers=auth_header(admin)).json()["data"]["items"]
    actions = {item["action"] for item in logs}
    assert "CREATE" in actions
    assert "UPLOAD" in actions or "CREATE" in actions
    assert any(item.get("entity_id") in {order["id"], auth_id, report_id} for item in logs)

    assert client.get("/api/ai/status", headers=auth_header(provider)).status_code == 200
    assert client.post(
        "/api/ai/prior-authorization-assistant",
        headers=auth_header(insurer),
        json={"authorization_id": auth_id},
    ).status_code == 200
    assert client.get("/api/audit-logs", headers=auth_header(patient)).status_code == 403
    assert client.post(
        f"/api/insurer/authorizations/{auth_id}/deny",
        headers=auth_header(provider),
        json={"reason": "should fail"},
    ).status_code == 403
