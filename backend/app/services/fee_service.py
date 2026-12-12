from decimal import Decimal
from sqlalchemy import or_, select

from app.extensions import db
from app.models import Currency, FeeRule
from app.models.mixins import utcnow
from app.services.money import format_amount, to_decimal

ZERO = Decimal("0")


class FeeService:
    def active_rule(self, transaction_type: str, currency_code: str) -> FeeRule | None:
        now = utcnow()
        statement = (
            select(FeeRule)
            .where(
                FeeRule.transaction_type == transaction_type,
                FeeRule.currency_code == currency_code,
                FeeRule.is_active.is_(True),
                FeeRule.valid_from <= now,
                or_(FeeRule.valid_to.is_(None), FeeRule.valid_to >= now),
            )
            .order_by(FeeRule.valid_from.desc())
        )
        return db.session.scalars(statement).first()

    def calculate(self, transaction_type: str, amount: Decimal, currency: Currency) -> Decimal:
        rule = self.active_rule(transaction_type, currency.code)
        if rule is None:
            return ZERO

        fee = to_decimal(rule.fixed_fee) + (
            amount * to_decimal(rule.percentage_fee) / Decimal("100")
        )
        if rule.min_fee is not None and fee < to_decimal(rule.min_fee):
            fee = to_decimal(rule.min_fee)
        if rule.max_fee is not None and fee > to_decimal(rule.max_fee):
            fee = to_decimal(rule.max_fee)

        quantum = Decimal(1).scaleb(-currency.decimal_places)
        fee = fee.quantize(quantum)
        if fee < ZERO:
            return ZERO
        return fee

    def public_rule(self, rule: FeeRule, currency: Currency) -> dict:
        return {
            "fixed_fee": format_amount(rule.fixed_fee, currency.decimal_places),
            "percentage_fee": str(rule.percentage_fee),
            "min_fee": format_amount(rule.min_fee, currency.decimal_places),
            "max_fee": (
                format_amount(rule.max_fee, currency.decimal_places)
                if rule.max_fee is not None
                else None
            ),
        }
