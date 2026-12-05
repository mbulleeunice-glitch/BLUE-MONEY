from app import create_app


def test_registration_login_and_logout(client):
    registration = client.post("/auth/register", json={
        "full_name": "Mboule Test",
        "phone": "+237650000001",
        "password": "Secret123!",
    })

    assert registration.status_code == 201
    assert registration.get_json()["user"]["phone"] == "+237650000001"

    login = client.post("/auth/login", json={
        "phone": "+237650000001",
        "password": "Secret123!",
    })

    assert login.status_code == 200
    assert login.get_json()["authenticated"] is True

    logout = client.post("/auth/logout")

    assert logout.status_code == 200
    assert logout.get_json()["authenticated"] is False


def test_duplicate_phone_is_rejected(client):
    payload = {
        "full_name": "Mboule Test",
        "phone": "+237650000001",
        "password": "Secret123!",
    }

    assert client.post("/auth/register", json=payload).status_code == 201

    duplicate = client.post("/auth/register", json=payload)

    assert duplicate.status_code == 409
    assert duplicate.get_json()["error"]["code"] == "PHONE_ALREADY_USED"


def test_wrong_password_is_rejected(client):
    client.post("/auth/register", json={
        "full_name": "Mboule Test",
        "phone": "+237650000001",
        "password": "Secret123!",
    })

    login = client.post("/auth/login", json={
        "phone": "+237650000001",
        "password": "WrongPassword!",
    })

    assert login.status_code == 401
    assert login.get_json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_logout_requires_active_session(client):
    response = client.post("/auth/logout")

    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "UNAUTHENTICATED"


def test_profile_requires_login_and_returns_authenticated_user(client):
    anonymous = client.get("/auth/me")

    assert anonymous.status_code == 401
    assert anonymous.get_json()["error"]["code"] == "UNAUTHENTICATED"

    client.post("/auth/register", json={
        "full_name": "Mboule Test",
        "phone": "+237650000001",
        "password": "Secret123!",
    })
    client.post("/auth/login", json={
        "phone": "+237650000001",
        "password": "Secret123!",
    })

    profile = client.get("/auth/me")

    assert profile.status_code == 200
    assert profile.get_json()["user"] == {
        "full_name": "Mboule Test",
        "phone": "+237650000001",
    }
