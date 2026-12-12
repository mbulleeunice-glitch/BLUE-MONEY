from sqlalchemy import CheckConstraint, Index, event

from app.extensions import db
from app.models.constants import LedgerAccountType, LedgerDirection, in_check
from app.models.mixins import CreatedAtMixin, UUIDPrimaryKeyMixin


class LedgerAccount(UUIDPrimaryKeyMixin, db.Model):
    __tablename__ = "ledger_accounts"
    __table_args__ = (
        CheckConstraint(in_check("account_type", LedgerAccountType.ALL), name="account_type_values"),
        CheckConstraint(
            "account_type <> 'WALLET' OR owner_wallet_id IS NOT NULL",
            name="wallet_account_has_owner",
        ),
        CheckConstraint(
            "account_type = 'WALLET' OR owner_wallet_id IS NULL",
            name="system_account_has_no_owner",
        ),
    )

    code = db.Column(db.String(64), nullable=False, unique=True)
    account_type = db.Column(db.String(20), nullable=False)
    owner_wallet_id = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("wallets.id", ondelete="RESTRICT"),
        nullable=True,
        unique=True,
    )
    currency_code = db.Column(
        db.String(3),
        db.ForeignKey("currencies.code", ondelete="RESTRICT"),
        nullable=False,
    )
    is_active = db.Column(db.Boolean, nullable=False, default=True, server_default=db.true())

    owner_wallet = db.relationship(
        "Wallet",
        back_populates="ledger_account",
        foreign_keys=[owner_wallet_id],
    )
    currency = db.relationship("Currency")
    entries = db.relationship("LedgerEntry", back_populates="account")

    def __repr__(self) -> str:
        return f"<LedgerAccount {self.code}>"


class LedgerEntry(UUIDPrimaryKeyMixin, CreatedAtMixin, db.Model):
    __tablename__ = "ledger_entries"
    __table_args__ = (
        CheckConstraint(in_check("direction", LedgerDirection.ALL), name="direction_values"),
        CheckConstraint("amount > 0", name="amount_positive"),
        Index("ix_ledger_entries_transaction_id", "transaction_id"),
        Index("ix_ledger_entries_account_created_at", "ledger_account_id", "created_at"),
    )

    transaction_id = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("transactions.id", ondelete="RESTRICT"),
        nullable=False,
    )
    ledger_account_id = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("ledger_accounts.id", ondelete="RESTRICT"),
        nullable=False,
    )
    direction = db.Column(db.String(10), nullable=False)
    amount = db.Column(db.Numeric(20, 2), nullable=False)

    transaction = db.relationship("Transaction", back_populates="ledger_entries")
    account = db.relationship("LedgerAccount", back_populates="entries")

    def __repr__(self) -> str:
        return f"<LedgerEntry {self.direction} {self.amount}>"


@event.listens_for(LedgerEntry, "before_update")
def _forbid_ledger_entry_update(_mapper, _connection, _target):
    raise ValueError("Une ecriture comptable finalisee est immuable.")


@event.listens_for(LedgerEntry, "before_delete")
def _forbid_ledger_entry_delete(_mapper, _connection, _target):
    raise ValueError("Une ecriture comptable finalisee ne peut pas etre supprimee.")
