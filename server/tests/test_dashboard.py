from tests.conftest import login


def test_patient_dashboard(client):
    token = login(client, "patient@caregate.demo")
    response = client.get("/api/dashboard", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["role"] == "PATIENT"
    assert data["patient"]["stats"]["reportsAvailable"] >= 1
    assert data["patient"]["qrToken"]


def test_provider_dashboard(client):
    token = login(client, "doctor@caregate.demo")
    response = client.get("/api/dashboard", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["role"] == "DOCTOR"
    assert len(data["provider"]["coordinationPatients"]) >= 1


def test_lab_qr_check_in(client):
    patient_token = login(client, "patient@caregate.demo")
    dashboard = client.get("/api/dashboard", headers={"Authorization": f"Bearer {patient_token}"}).json()
    qr_token = dashboard["data"]["patient"]["qrToken"]

    lab_token = login(client, "lab@caregate.demo")
    lookup = client.get(
        f"/api/diagnostic-orders/by-qr/{qr_token}",
        headers={"Authorization": f"Bearer {lab_token}"},
    )
    assert lookup.status_code == 200
    assert lookup.json()["data"]["qr_token"] == qr_token

    checkin = client.post(
        f"/api/diagnostic-orders/by-qr/{qr_token}/check-in",
        headers={"Authorization": f"Bearer {lab_token}"},
    )
    assert checkin.status_code == 200
    assert checkin.json()["data"]["checked_in_at"] is not None


def test_list_orders_requires_role(client):
    token = login(client, "insurer@caregate.demo")
    response = client.get("/api/diagnostic-orders", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403
