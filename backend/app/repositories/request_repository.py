from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.extensions import db
from app.models import DepositRequest, Wallet, WithdrawalRequest


def _statuses(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip().upper() for item in value.split(",") if item.strip()]


class RequestRepository:
    def list_deposits(
        self,
        wallet_id=None,
        status: str | None = None,
        page: int = 1,
        per_page: int = 20,
    ):
        statement = (
            select(DepositRequest)
            .options(
                joinedload(DepositRequest.customer_wallet).joinedload(Wallet.owner),
                joinedload(DepositRequest.customer_wallet).joinedload(Wallet.currency),
                joinedload(DepositRequest.transaction),
            )
            .order_by(DepositRequest.requested_at.desc())
        )
        if wallet_id is not None:
            statement = statement.where(DepositRequest.customer_wallet_id == wallet_id)
        statuses = _statuses(status)
        if statuses:
            statement = statement.where(DepositRequest.status.in_(statuses))
        return db.paginate(statement, page=page, per_page=per_page, error_out=False)

    def list_withdrawals(
        self,
        wallet_id=None,
        status: str | None = None,
        page: int = 1,
        per_page: int = 20,
    ):
        statement = (
            select(WithdrawalRequest)
            .options(
                joinedload(WithdrawalRequest.customer_wallet).joinedload(Wallet.owner),
                joinedload(WithdrawalRequest.customer_wallet).joinedload(Wallet.currency),
                joinedload(WithdrawalRequest.transaction),
            )
            .order_by(WithdrawalRequest.requested_at.desc())
        )
        if wallet_id is not None:
            statement = statement.where(WithdrawalRequest.customer_wallet_id == wallet_id)
        statuses = _statuses(status)
        if statuses:
            statement = statement.where(WithdrawalRequest.status.in_(statuses))
        return db.paginate(statement, page=page, per_page=per_page, error_out=False)
