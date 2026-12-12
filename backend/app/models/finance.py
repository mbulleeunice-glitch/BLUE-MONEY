from sqlalchemy import CheckConstraint, Index

from app.extensions import db
from app.models.constants import TransactionType, in_check
from app.models.mixins import UUIDPrimaryKeyMixin, utcnow


class FeeRule(UUIDPrimaryKeyMixin, db.Model):
    __tablename__ = "fee_rules"
    __table_args__ = (
        CheckConstraint(in_check("transaction_type", TransactionType.ALL), name="transaction_type_values"),
        CheckConstraint("fixed_fee >= 0", name="fixed_fee_not_negative"),
        CheckConstraint("percentage_fee >= 0 AND percentage_fee <= 100", name="percentage_fee_range"),
        CheckConstraint("min_fee >= 0", name="min_fee_not_negative"),
        CheckConstraint("max_fee IS NULL OR max_fee >= 0", name="max_fee_not_negative"),
        CheckConstraint("max_fee IS NULL OR max_fee >= min_fee", name="fee_bounds_valid"),
        CheckConstraint("valid_to IS NULL OR valid_to >= valid_from", name="validity_range"),
        Index("ix_fee_rules_lookup", "transaction_type", "currency_code", "is_active"),
    )

    transaction_type = db.Column(db.String(20), nullable=False)
    currency_code = db.Column(
        db.String(3),
        db.ForeignKey("currencies.code", ondelete="RESTRICT"),
        nullable=False,
    )
    fixed_fee = db.Column(db.Numeric(20, 2), nullable=False, default=0, server_default="0")
    percentage_fee = db.Column(db.Numeric(5, 2), nullable=False, default=0, server_default="0")
    min_fee = db.Column(db.Numeric(20, 2), nullable=False, default=0, server_default="0")
    max_fee = db.Column(db.Numeric(20, 2), nullable=True)
    valid_from = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=db.func.now(),
    )
    valid_to = db.Column(db.DateTime(timezone=True), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True, server_default=db.true())

    currency = db.relationship("Currency")


class TransactionLimit(UUIDPrimaryKeyMixin, db.Model):
    __tablename__ = "transaction_limits"
    __table_args__ = (
        CheckConstraint(in_check("transaction_type", TransactionType.ALL), name="transaction_type_values"),
        CheckConstraint("min_amount >= 0", name="min_amount_not_negative"),
        CheckConstraint("max_amount >= min_amount", name="amount_bounds_valid"),
        CheckConstraint("daily_limit IS NULL OR daily_limit > 0", name="daily_limit_positive"),
        CheckConstraint("monthly_limit IS NULL OR monthly_limit > 0", name="monthly_limit_positive"),
        CheckConstraint("valid_to IS NULL OR valid_to >= valid_from", name="validity_range"),
        Index("ix_transaction_limits_lookup", "role_code", "transaction_type", "currency_code", "is_active"),
    )

    role_code = db.Column(
        db.String(32),
        db.ForeignKey("roles.code", ondelete="RESTRICT"),
        nullable=False,
    )
    transaction_type = db.Column(db.String(20), nullable=False)
    currency_code = db.Column(
        db.String(3),
        db.ForeignKey("currencies.code", ondelete="RESTRICT"),
        nullable=False,
    )
    min_amount = db.Column(db.Numeric(20, 2), nullable=False, default=0, server_default="0")
    max_amount = db.Column(db.Numeric(20, 2), nullable=False)
    daily_limit = db.Column(db.Numeric(20, 2), nullable=True)
    monthly_limit = db.Column(db.Numeric(20, 2), nullable=True)
    valid_from = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=db.func.now(),
    )
    valid_to = db.Column(db.DateTime(timezone=True), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True, server_default=db.true())

    currency = db.relationship("Currency")
    role = db.relationship("Role")
