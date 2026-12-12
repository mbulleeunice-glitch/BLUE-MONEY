from app.seed import seed_demo_data


def register(client, phone, full_name="Client Test"):
    response = client.post(
        "/auth/register",
        json={
            "full_name": full_name,
            "phone": phone,
            "password": "Secret123!",
        },
    )
    assert response.status_code == 201, response.get_json()
    return response


def login(client, phone, password="Secret123!"):
    response = client.post("/auth/login", json={"phone": phone, "password": password})
    assert response.status_code == 200, response.get_json()
    return response


def test_bearer_token_authenticates_a_second_device(app):
    first_device = app.test_client()
    registration = register(first_device, "+237650000020")
    token = registration.get_json()["token"]

    second_device = app.test_client()
    headers = {"Authorization": f"Bearer {token}"}

    profile = second_device.get("/auth/me", headers=headers)
    assert profile.status_code == 200, profile.get_json()
    assert profile.get_json()["user"]["phone"] == "+237650000020"
    assert "CUSTOMER" in profile.get_json()["roles"]

    wallet = second_device.get("/wallet", headers=headers)
    assert wallet.status_code == 200
    assert wallet.get_json()["wallet"]["currency"] == "XAF"

    assert second_device.get("/wallet").status_code == 401


def test_invalid_bearer_token_is_rejected(client):
    response = client.get("/wallet", headers={"Authorization": "Bearer not-a-token"})

    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "UNAUTHENTICATED"


def test_customer_and_agent_see_the_right_request_scope(client):
    seed_demo_data()
    register(client, "+237650000021")
    deposit = client.post(
        "/wallet/deposits",
        json={"amount": 1500, "idempotency_key": "cross-device-deposit-1"},
    )
    assert deposit.status_code == 201, deposit.get_json()
    reference = deposit.get_json()["deposit"]["reference"]

    customer_list = client.get("/wallet/deposits")
    assert customer_list.status_code == 200
    customer_body = customer_list.get_json()
    assert customer_body["scope"] == "own"
    assert reference in [item["reference"] for item in customer_body["items"]]
    assert customer_body["items"][0]["customer_phone"] == "+237650000021"

    client.post("/auth/logout")
    login(client, "+237650000099", "Agent123!")

    agent_list = client.get("/wallet/deposits")
    assert agent_list.status_code == 200
    agent_body = agent_list.get_json()
    assert agent_body["scope"] == "all"
    assert reference in [item["reference"] for item in agent_body["items"]]


def test_web_client_pages_are_served(client):
    anonymous = client.get("/app")
    assert anonymous.status_code == 302
    assert anonymous.headers["Location"].endswith("/login")

    login_page = client.get("/login")
    assert login_page.status_code == 200
    assert b"BLUE" in login_page.data

    register(client, "+237650000022")
    app_page = client.get("/app")
    assert app_page.status_code == 200
    assert b"BLUE" in app_page.data
    assert b"/static/app.js" in app_page.data
