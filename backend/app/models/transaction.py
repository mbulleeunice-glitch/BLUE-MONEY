from sqlalchemy import CheckConstraint, Index

from app.extensions import db
from app.models.constants import TransactionStatus, TransactionType, in_check
from app.models.mixins import (
    CreatedAtMixin,
    JSON_TYPE,
    UUIDPrimaryKeyMixin,
    new_transaction_reference,
    utcnow,
)


class Transaction(UUIDPrimaryKeyMixin, CreatedAtMixin, db.Model):
    __tablename__ = "transactions"
    __table_args__ = (
        CheckConstraint("amount > 0", name="amount_positive"),
        CheckConstraint("fee_amount >= 0", name="fee_not_negative"),
        CheckConstraint(in_check("type", TransactionType.ALL), name="type_values"),
        CheckConstraint(in_check("status", TransactionStatus.ALL), name="status_values"),
        CheckConstraint(
            "type <> 'TRANSFER' OR ("
            "sender_wallet_id IS NOT NULL AND receiver_wallet_id IS NOT NULL "
            "AND sender_wallet_id <> receiver_wallet_id)",
            name="transfer_wallets_distinct",
        ),
        CheckConstraint(
            "type <> 'DEPOSIT' OR receiver_wallet_id IS NOT NULL",
            name="deposit_has_receiver",
        ),
        CheckConstraint(
            "type <> 'WITHDRAWAL' OR sender_wallet_id IS NOT NULL",
            name="withdrawal_has_sender",
        ),
        Index("ix_transactions_created_at", "created_at"),
        Index("ix_transactions_sender_created_at", "sender_wallet_id", "created_at"),
        Index("ix_transactions_receiver_created_at", "receiver_wallet_id", "created_at"),
        Index("ix_transactions_status_created_at", "status", "created_at"),
    )

    reference = db.Column(
        db.String(40),
        nullable=False,
        unique=True,
        default=new_transaction_reference,
    )
    type = db.Column(db.String(20), nullable=False)
    status = db.Column(
        db.String(20),
        nullable=False,
        default=TransactionStatus.PENDING,
        server_default=TransactionStatus.PENDING,
    )
    currency_code = db.Column(
        db.String(3),
        db.ForeignKey("currencies.code", ondelete="RESTRICT"),
        nullable=False,
    )
    amount = db.Column(db.Numeric(20, 2), nullable=False)
    fee_amount = db.Column(
        db.Numeric(20, 2),
        nullable=False,
        default=0,
        server_default="0",
    )
    sender_wallet_id = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("wallets.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    receiver_wallet_id = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("wallets.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    initiated_by = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    idempotency_key = db.Column(db.String(128), nullable=True, unique=True)
    description = db.Column(db.String(255), nullable=True)
    completed_at = db.Column(db.DateTime(timezone=True), nullable=True)

    currency = db.relationship("Currency")
    sender_wallet = db.relationship("Wallet", foreign_keys=[sender_wallet_id])
    receiver_wallet = db.relationship("Wallet", foreign_keys=[receiver_wallet_id])
    initiated_by_user = db.relationship("User", foreign_keys=[initiated_by])
    ledger_entries = db.relationship(
        "LedgerEntry",
        back_populates="transaction",
        cascade="all, delete-orphan",
        order_by="LedgerEntry.created_at",
    )
    status_history = db.relationship(
        "TransactionStatusHistory",
        back_populates="transaction",
        cascade="all, delete-orphan",
        order_by="TransactionStatusHistory.changed_at",
    )

    def __repr__(self) -> str:
        return f"<Transaction {self.reference} {self.type} {self.status}>"


class TransactionStatusHistory(UUIDPrimaryKeyMixin, db.Model):
    __tablename__ = "transaction_status_history"
    __table_args__ = (
        CheckConstraint(
            f"old_status IS NULL OR {in_check('old_status', TransactionStatus.ALL)}",
            name="old_status_values",
        ),
        CheckConstraint(in_check("new_status", TransactionStatus.ALL), name="new_status_values"),
        Index("ix_transaction_status_history_transaction", "transaction_id", "changed_at"),
    )

    transaction_id = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("transactions.id", ondelete="CASCADE"),
        nullable=False,
    )
    old_status = db.Column(db.String(20), nullable=True)
    new_status = db.Column(db.String(20), nullable=False)
    changed_by = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reason = db.Column(db.String(255), nullable=True)
    changed_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=db.func.now(),
    )

    transaction = db.relationship("Transaction", back_populates="status_history")
    changed_by_user = db.relationship("User", foreign_keys=[changed_by])


class IdempotencyKey(UUIDPrimaryKeyMixin, CreatedAtMixin, db.Model):
    __tablename__ = "idempotency_keys"

    actor_user_id = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    key = db.Column(db.String(128), nullable=False, unique=True)
    request_hash = db.Column(db.String(64), nullable=False)
    response_status = db.Column(db.Integer, nullable=True)
    response_body = db.Column(JSON_TYPE, nullable=True)
    transaction_id = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("transactions.id", ondelete="SET NULL"),
        nullable=True,
    )
    expires_at = db.Column(db.DateTime(timezone=True), nullable=True)

    actor = db.relationship("User", foreign_keys=[actor_user_id])
    transaction = db.relationship("Transaction", foreign_keys=[transaction_id])

    def __repr__(self) -> str:
        return f"<IdempotencyKey {self.key}>"
