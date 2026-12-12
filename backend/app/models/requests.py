from sqlalchemy import CheckConstraint, Index

from app.extensions import db
from app.models.constants import RequestStatus, in_check
from app.models.mixins import UUIDPrimaryKeyMixin, new_deposit_reference, new_withdrawal_reference, utcnow


class DepositRequest(UUIDPrimaryKeyMixin, db.Model):
    __tablename__ = "deposit_requests"
    __table_args__ = (
        CheckConstraint("amount > 0", name="amount_positive"),
        CheckConstraint(in_check("status", RequestStatus.ALL), name="status_values"),
        Index("ix_deposit_requests_status_requested_at", "status", "requested_at"),
    )

    reference = db.Column(
        db.String(40),
        nullable=False,
        unique=True,
        default=new_deposit_reference,
    )
    customer_wallet_id = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("wallets.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    agent_user_id = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    amount = db.Column(db.Numeric(20, 2), nullable=False)
    status = db.Column(
        db.String(20),
        nullable=False,
        default=RequestStatus.SUBMITTED,
        server_default=RequestStatus.SUBMITTED,
    )
    requested_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=db.func.now(),
    )
    approved_at = db.Column(db.DateTime(timezone=True), nullable=True)
    transaction_id = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("transactions.id", ondelete="SET NULL"),
        nullable=True,
        unique=True,
    )

    customer_wallet = db.relationship("Wallet", foreign_keys=[customer_wallet_id])
    agent_user = db.relationship("User", foreign_keys=[agent_user_id])
    transaction = db.relationship("Transaction", foreign_keys=[transaction_id])


class WithdrawalRequest(UUIDPrimaryKeyMixin, db.Model):
    __tablename__ = "withdrawal_requests"
    __table_args__ = (
        CheckConstraint("amount > 0", name="amount_positive"),
        CheckConstraint(in_check("status", RequestStatus.ALL), name="status_values"),
        Index("ix_withdrawal_requests_status_requested_at", "status", "requested_at"),
    )

    reference = db.Column(
        db.String(40),
        nullable=False,
        unique=True,
        default=new_withdrawal_reference,
    )
    customer_wallet_id = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("wallets.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    agent_user_id = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    amount = db.Column(db.Numeric(20, 2), nullable=False)
    status = db.Column(
        db.String(20),
        nullable=False,
        default=RequestStatus.SUBMITTED,
        server_default=RequestStatus.SUBMITTED,
    )
    requested_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=db.func.now(),
    )
    approved_at = db.Column(db.DateTime(timezone=True), nullable=True)
    transaction_id = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("transactions.id", ondelete="SET NULL"),
        nullable=True,
        unique=True,
    )

    customer_wallet = db.relationship("Wallet", foreign_keys=[customer_wallet_id])
    agent_user = db.relationship("User", foreign_keys=[agent_user_id])
    transaction = db.relationship("Transaction", foreign_keys=[transaction_id])
