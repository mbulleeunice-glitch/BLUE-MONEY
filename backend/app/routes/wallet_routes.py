from flask import Blueprint, jsonify, request

from app.repositories.request_repository import RequestRepository
from app.repositories.transaction_repository import TransactionRepository
from app.repositories.wallet_repository import WalletRepository
from app.routes.helpers import current_user, is_agent_or_admin
from app.services.deposit_service import DepositService
from app.services.transfer_service import TransferService
from app.services.withdrawal_service import WithdrawalService
from app.utils.errors import ApiError


wallet_blueprint = Blueprint("wallet", __name__, url_prefix="/wallet")


def _wallet_for(user):
    wallet = WalletRepository().get_by_owner(user.id)
    if wallet is None:
        raise ApiError("WALLET_NOT_FOUND", "Aucun portefeuille n'est associe a ce compte.", 404)
    return wallet


def _page_args() -> tuple[int, int]:
    page = max(request.args.get("page", 1, type=int) or 1, 1)
    per_page = min(max(request.args.get("per_page", 20, type=int) or 20, 1), 100)
    return page, per_page


def _paginated(items, pagination) -> dict:
    return {
        "items": items,
        "page": pagination.page,
        "per_page": pagination.per_page,
        "total": pagination.total,
        "pages": pagination.pages,
    }


def _transaction_payload(transaction, wallet_id=None) -> dict:
    return TransactionRepository().to_public_dict(transaction, wallet_id)


@wallet_blueprint.get("")
def get_wallet():
    user = current_user()
    wallet = _wallet_for(user)
    return jsonify({"wallet": WalletRepository().to_public_dict(wallet)}), 200


@wallet_blueprint.get("/transactions")
def list_transactions():
    user = current_user()
    wallet = _wallet_for(user)
    page, per_page = _page_args()
    transaction_type = request.args.get("type") or None
    status = request.args.get("status") or None

    pagination = TransactionRepository().list_for_wallet(
        wallet.id,
        page=page,
        per_page=per_page,
        transaction_type=transaction_type,
        status=status,
    )
    items = [
        TransactionRepository().to_public_dict(transaction, wallet.id)
        for transaction in pagination.items
    ]
    return jsonify(_paginated(items, pagination)), 200


@wallet_blueprint.get("/deposits")
def list_deposits():
    user = current_user()
    page, per_page = _page_args()
    scope = "all" if is_agent_or_admin(user) else "own"
    wallet_id = None
    if scope == "own":
        wallet_id = _wallet_for(user).id
    status = request.args.get("status") or None

    pagination = RequestRepository().list_deposits(
        wallet_id=wallet_id,
        status=status,
        page=page,
        per_page=per_page,
    )
    service = DepositService()
    items = [service.to_public_dict(item) for item in pagination.items]
    payload = _paginated(items, pagination)
    payload["scope"] = scope
    return jsonify(payload), 200


@wallet_blueprint.get("/withdrawals")
def list_withdrawals():
    user = current_user()
    page, per_page = _page_args()
    scope = "all" if is_agent_or_admin(user) else "own"
    wallet_id = None
    if scope == "own":
        wallet_id = _wallet_for(user).id
    status = request.args.get("status") or None

    pagination = RequestRepository().list_withdrawals(
        wallet_id=wallet_id,
        status=status,
        page=page,
        per_page=per_page,
    )
    service = WithdrawalService()
    items = [service.to_public_dict(item) for item in pagination.items]
    payload = _paginated(items, pagination)
    payload["scope"] = scope
    return jsonify(payload), 200


@wallet_blueprint.post("/transfer")
def transfer():
    user = current_user()
    wallet = _wallet_for(user)
    data = request.get_json(silent=True) or {}
    transaction, replayed = TransferService().transfer(
        user,
        data.get("receiver_phone", ""),
        data.get("amount"),
        data.get("idempotency_key"),
        data.get("description"),
    )
    return (
        jsonify(
            {
                "transaction": _transaction_payload(transaction, wallet.id),
                "replayed": replayed,
            }
        ),
        200 if replayed else 201,
    )


@wallet_blueprint.post("/deposits")
def create_deposit():
    user = current_user()
    data = request.get_json(silent=True) or {}
    deposit_request, replayed = DepositService().create_request(
        user,
        data.get("amount"),
        data.get("idempotency_key"),
    )
    return (
        jsonify(
            {
                "deposit": DepositService().to_public_dict(deposit_request),
                "replayed": replayed,
            }
        ),
        200 if replayed else 201,
    )


@wallet_blueprint.post("/deposits/<reference>/approve")
def approve_deposit(reference: str):
    user = current_user()
    data = request.get_json(silent=True) or {}
    transaction, replayed = DepositService().approve(
        user,
        reference,
        data.get("idempotency_key"),
    )
    return (
        jsonify(
            {
                "transaction": _transaction_payload(transaction),
                "replayed": replayed,
            }
        ),
        200 if replayed else 201,
    )


@wallet_blueprint.post("/withdrawals")
def create_withdrawal():
    user = current_user()
    data = request.get_json(silent=True) or {}
    withdrawal_request, replayed = WithdrawalService().create_request(
        user,
        data.get("amount"),
        data.get("idempotency_key"),
    )
    return (
        jsonify(
            {
                "withdrawal": WithdrawalService().to_public_dict(withdrawal_request),
                "replayed": replayed,
            }
        ),
        200 if replayed else 201,
    )


@wallet_blueprint.post("/withdrawals/<reference>/approve")
def approve_withdrawal(reference: str):
    user = current_user()
    data = request.get_json(silent=True) or {}
    transaction, replayed = WithdrawalService().approve(
        user,
        reference,
        data.get("idempotency_key"),
    )
    return (
        jsonify(
            {
                "transaction": _transaction_payload(transaction),
                "replayed": replayed,
            }
        ),
        200 if replayed else 201,
    )
