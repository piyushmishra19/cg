from tests.conftest import login


def test_login_success(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "doctor@caregate.demo", "password": "demo1234"},
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["token"]
    assert data["user"]["email"] == "doctor@caregate.demo"
    assert data["user"]["role"]["name"] == "PROVIDER"


def test_login_rejects_bad_password(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "doctor@caregate.demo", "password": "wrongpass"},
    )
    assert response.status_code == 401
    assert response.json()["success"] is False


def test_register_accepts_frontend_role(client):
    response = client.post(
        "/api/auth/register",
        json={
            "email": "new.patient@caregate.demo",
            "password": "Demo12345",
            "first_name": "Nina",
            "last_name": "Patel",
            "role": "DOCTOR",
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["data"]["user"]["role"]["name"] == "PROVIDER"


def test_me_requires_auth(client):
    response = client.get("/api/auth/me")
    assert response.status_code == 401


def test_me_with_token(client):
    token = login(client)
    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["data"]["email"] == "patient@caregate.demo"
