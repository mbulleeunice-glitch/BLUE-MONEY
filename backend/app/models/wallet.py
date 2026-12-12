from sqlalchemy import CheckConstraint

from app.extensions import db
from app.models.constants import WalletStatus, in_check
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin, new_wallet_number, utcnow


class Currency(db.Model):
    __tablename__ = "currencies"
    __table_args__ = (
        CheckConstraint("decimal_places >= 0 AND decimal_places <= 6", name="decimal_places_range"),
    )

    code = db.Column(db.String(3), primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    decimal_places = db.Column(db.SmallInteger, nullable=False, default=0, server_default="0")
    is_active = db.Column(db.Boolean, nullable=False, default=True, server_default=db.true())

    def __repr__(self) -> str:
        return f"<Currency {self.code}>"


class Wallet(UUIDPrimaryKeyMixin, TimestampMixin, db.Model):
    __tablename__ = "wallets"
    __table_args__ = (
        CheckConstraint(in_check("wallet_status", WalletStatus.ALL), name="wallet_status_values"),
    )

    wallet_number = db.Column(
        db.String(32),
        nullable=False,
        unique=True,
        default=new_wallet_number,
    )
    owner_user_id = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    currency_code = db.Column(
        db.String(3),
        db.ForeignKey("currencies.code", ondelete="RESTRICT"),
        nullable=False,
    )
    wallet_status = db.Column(
        db.String(20),
        nullable=False,
        default=WalletStatus.ACTIVE,
        server_default=WalletStatus.ACTIVE,
    )

    owner = db.relationship("User", back_populates="wallets")
    currency = db.relationship("Currency")
    ledger_account = db.relationship(
        "LedgerAccount",
        back_populates="owner_wallet",
        uselist=False,
        foreign_keys="LedgerAccount.owner_wallet_id",
    )
    balance_cache = db.relationship(
        "WalletBalanceCache",
        back_populates="wallet",
        uselist=False,
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Wallet {self.wallet_number}>"


class WalletBalanceCache(db.Model):
    """Read-optimised balance, always rebuilt from ledger entries.

    It is updated inside the same SQL transaction as the ledger entries. The
    ledger remains the source of truth and can recompute this value at any
    time.
    """

    __tablename__ = "wallet_balance_cache"
    __table_args__ = (
        CheckConstraint("balance >= 0", name="balance_not_negative"),
    )

    wallet_id = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("wallets.id", ondelete="CASCADE"),
        primary_key=True,
    )
    balance = db.Column(
        db.Numeric(20, 2),
        nullable=False,
        default=0,
        server_default="0",
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
        server_default=db.func.now(),
    )

    wallet = db.relationship("Wallet", back_populates="balance_cache")
