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


def logout(client):
    response = client.post("/auth/logout")
    assert response.status_code == 200


def test_registration_creates_a_wallet(client):
    register(client, "+237650000010")
    login(client, "+237650000010")

    response = client.get("/wallet")

    assert response.status_code == 200
    wallet = response.get_json()["wallet"]
    assert wallet["wallet_number"].startswith("BM-WAL-")
    assert wallet["currency"] == "XAF"
    assert wallet["status"] == "ACTIVE"
    assert wallet["balance"] == "0"


def test_wallet_requires_authentication(client):
    response = client.get("/wallet")

    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "UNAUTHENTICATED"


def test_deposit_request_and_agent_approval(client, app):
    seed_demo_data()
    register(client, "+237650000010")
    login(client, "+237650000010")

    deposit = client.post(
        "/wallet/deposits",
        json={"amount": 5000, "idempotency_key": "route-deposit-request-1"},
    )

    assert deposit.status_code == 201, deposit.get_json()
    deposit_body = deposit.get_json()["deposit"]
    assert deposit_body["amount"] == "5000"
    assert deposit_body["status"] == "SUBMITTED"

    logout(client)
    login(client, "+237650000099", "Agent123!")

    approval = client.post(
        f"/wallet/deposits/{deposit_body['reference']}/approve",
        json={"idempotency_key": "route-deposit-approval-1"},
    )

    assert approval.status_code == 201, approval.get_json()
    transaction = approval.get_json()["transaction"]
    assert transaction["status"] == "COMPLETED"
    assert transaction["amount"] == "5000"

    logout(client)
    login(client, "+237650000010")
    wallet = client.get("/wallet").get_json()["wallet"]
    assert wallet["balance"] == "5000"


def test_transfer_route_updates_history_and_is_idempotent(client):
    seed_demo_data()
    login(client, "+237650000001")

    first = client.post(
        "/wallet/transfer",
        json={
            "receiver_phone": "+237650000002",
            "amount": 2500,
            "idempotency_key": "route-transfer-1",
            "description": "Test transfert",
        },
    )

    assert first.status_code == 201, first.get_json()
    transaction = first.get_json()["transaction"]
    assert transaction["status"] == "COMPLETED"
    assert transaction["direction"] == "DEBIT"
    assert transaction["counterparty"] == "+237650000002"

    replay = client.post(
        "/wallet/transfer",
        json={
            "receiver_phone": "+237650000002",
            "amount": 2500,
            "idempotency_key": "route-transfer-1",
            "description": "Test transfert",
        },
    )

    assert replay.status_code == 200
    assert replay.get_json()["replayed"] is True
    assert replay.get_json()["transaction"]["reference"] == transaction["reference"]

    wallet = client.get("/wallet").get_json()["wallet"]
    assert wallet["balance"] == "22500"

    logout(client)
    login(client, "+237650000002")

    receiver_wallet = client.get("/wallet").get_json()["wallet"]
    assert receiver_wallet["balance"] == "12500"

    history = client.get("/wallet/transactions?page=1&per_page=10")
    assert history.status_code == 200
    items = history.get_json()["items"]
    assert any(
        item["direction"] == "CREDIT" and item["counterparty"] == "+237650000001"
        for item in items
    )


def test_withdrawal_above_balance_is_rejected_by_api(client):
    register(client, "+237650000011")
    login(client, "+237650000011")

    response = client.post(
        "/wallet/withdrawals",
        json={"amount": 1000, "idempotency_key": "route-withdrawal-too-high"},
    )

    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "INSUFFICIENT_FUNDS"


def test_withdrawal_flow(client):
    seed_demo_data()
    login(client, "+237650000001")

    request = client.post(
        "/wallet/withdrawals",
        json={"amount": 3000, "idempotency_key": "route-withdrawal-request-1"},
    )
    assert request.status_code == 201, request.get_json()
    reference = request.get_json()["withdrawal"]["reference"]

    logout(client)
    login(client, "+237650000099", "Agent123!")
    approval = client.post(
        f"/wallet/withdrawals/{reference}/approve",
        json={"idempotency_key": "route-withdrawal-approval-1"},
    )
    assert approval.status_code == 201, approval.get_json()
    assert approval.get_json()["transaction"]["status"] == "COMPLETED"

    logout(client)
    login(client, "+237650000001")
    wallet = client.get("/wallet").get_json()["wallet"]
    assert wallet["balance"] == "22000"
