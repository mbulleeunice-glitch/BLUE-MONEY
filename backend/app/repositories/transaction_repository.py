from decimal import Decimal

from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import joinedload

from app.extensions import db
from app.models import IdempotencyKey, LedgerEntry, Transaction, Wallet
from app.models.constants import LedgerDirection, TransactionStatus
from app.services.money import format_amount


class TransactionRepository:
    def get_by_id(self, transaction_id) -> Transaction | None:
        return db.session.get(Transaction, transaction_id)

    def get_by_reference(self, reference: str) -> Transaction | None:
        return db.session.scalar(select(Transaction).where(Transaction.reference == reference))

    def get_idempotency(self, key: str) -> IdempotencyKey | None:
        return db.session.scalar(select(IdempotencyKey).where(IdempotencyKey.key == key))

    def list_for_wallet(
        self,
        wallet_id,
        page: int = 1,
        per_page: int = 20,
        transaction_type: str | None = None,
        status: str | None = None,
    ):
        statement = (
            select(Transaction)
            .where(
                or_(
                    Transaction.sender_wallet_id == wallet_id,
                    Transaction.receiver_wallet_id == wallet_id,
                )
            )
            .options(
                joinedload(Transaction.currency),
                joinedload(Transaction.sender_wallet).joinedload(Wallet.owner),
                joinedload(Transaction.receiver_wallet).joinedload(Wallet.owner),
            )
            .order_by(Transaction.created_at.desc())
        )
        if transaction_type:
            statement = statement.where(Transaction.type == transaction_type)
        if status:
            statement = statement.where(Transaction.status == status)
        return db.paginate(statement, page=page, per_page=per_page, error_out=False)

    def ledger_totals(self, transaction_id) -> tuple[Decimal, Decimal]:
        debit = func.coalesce(
            func.sum(
                case(
                    (LedgerEntry.direction == LedgerDirection.DEBIT, LedgerEntry.amount),
                    else_=0,
                )
            ),
            0,
        )
        credit = func.coalesce(
            func.sum(
                case(
                    (LedgerEntry.direction == LedgerDirection.CREDIT, LedgerEntry.amount),
                    else_=0,
                )
            ),
            0,
        )
        statement = select(debit, credit).where(LedgerEntry.transaction_id == transaction_id)
        total_debit, total_credit = db.session.execute(statement).one()
        return Decimal(str(total_debit or 0)), Decimal(str(total_credit or 0))

    def to_public_dict(self, transaction: Transaction, wallet_id=None) -> dict:
        decimal_places = transaction.currency.decimal_places if transaction.currency else 0
        direction = None
        counterparty = None

        if wallet_id is not None:
            is_sender = transaction.sender_wallet_id == wallet_id
            is_receiver = transaction.receiver_wallet_id == wallet_id
            if is_sender:
                direction = "DEBIT"
                if transaction.receiver_wallet and transaction.receiver_wallet.owner:
                    counterparty = transaction.receiver_wallet.owner.phone_e164
            elif is_receiver:
                direction = "CREDIT"
                if transaction.sender_wallet and transaction.sender_wallet.owner:
                    counterparty = transaction.sender_wallet.owner.phone_e164

        return {
            "id": str(transaction.id),
            "reference": transaction.reference,
            "type": transaction.type,
            "status": transaction.status,
            "currency": transaction.currency_code,
            "amount": format_amount(transaction.amount, decimal_places),
            "fee_amount": format_amount(transaction.fee_amount, decimal_places),
            "direction": direction,
            "counterparty": counterparty,
            "description": transaction.description,
            "created_at": transaction.created_at.isoformat() if transaction.created_at else None,
            "completed_at": transaction.completed_at.isoformat() if transaction.completed_at else None,
        }

    def completed_total_for_actor(self, actor_user_id, transaction_type: str, since) -> Decimal:
        statement = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.initiated_by == actor_user_id,
            Transaction.type == transaction_type,
            Transaction.status == TransactionStatus.COMPLETED,
            Transaction.created_at >= since,
        )
        value = db.session.scalar(statement)
        return Decimal(str(value or 0))

    def completed_total_for_wallet(self, wallet_id, transaction_type: str, since) -> Decimal:
        if transaction_type in ("WITHDRAWAL", "TRANSFER"):
            wallet_column = Transaction.sender_wallet_id
        else:
            wallet_column = Transaction.receiver_wallet_id
        statement = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            wallet_column == wallet_id,
            Transaction.type == transaction_type,
            Transaction.status == TransactionStatus.COMPLETED,
            Transaction.created_at >= since,
        )
        value = db.session.scalar(statement)
        return Decimal(str(value or 0))
