from datetime import datetime, time, timezone
from decimal import Decimal

from sqlalchemy import or_, select

from app.extensions import db
from app.models import TransactionLimit
from app.models.constants import RoleCode
from app.models.mixins import utcnow
from app.repositories.transaction_repository import TransactionRepository
from app.repositories.user_repository import UserRepository
from app.utils.errors import ApiError


class LimitService:
    def _start_of_day(self, now: datetime) -> datetime:
        return datetime.combine(now.date(), time.min, tzinfo=timezone.utc)

    def _start_of_month(self, now: datetime) -> datetime:
        return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    def validate(self, wallet, transaction_type: str, amount: Decimal) -> None:
        owner = wallet.owner
        if owner is None:
            return

        role_codes = UserRepository().role_codes(owner) or [RoleCode.CUSTOMER]
        now = utcnow()
        statement = (
            select(TransactionLimit)
            .where(
                TransactionLimit.role_code.in_(role_codes),
                TransactionLimit.transaction_type == transaction_type,
                TransactionLimit.currency_code == wallet.currency_code,
                TransactionLimit.is_active.is_(True),
                TransactionLimit.valid_from <= now,
                or_(TransactionLimit.valid_to.is_(None), TransactionLimit.valid_to >= now),
            )
            .order_by(TransactionLimit.valid_from.desc())
        )
        limits = list(db.session.scalars(statement).all())
        if not limits:
            return

        repository = TransactionRepository()
        today_total = repository.completed_total_for_wallet(
            wallet.id,
            transaction_type,
            self._start_of_day(now),
        )
        month_total = repository.completed_total_for_wallet(
            wallet.id,
            transaction_type,
            self._start_of_month(now),
        )

        for limit in limits:
            if amount < Decimal(str(limit.min_amount)):
                raise ApiError(
                    "LIMIT_EXCEEDED",
                    "Le montant est inferieur au minimum autorise pour cette operation.",
                    422,
                )
            if amount > Decimal(str(limit.max_amount)):
                raise ApiError(
                    "LIMIT_EXCEEDED",
                    "Le montant depasse le maximum autorise pour cette operation.",
                    422,
                )
            if limit.daily_limit is not None and today_total + amount > Decimal(str(limit.daily_limit)):
                raise ApiError(
                    "DAILY_LIMIT_EXCEEDED",
                    "Le plafond journalier est depasse.",
                    422,
                )
            if limit.monthly_limit is not None and month_total + amount > Decimal(str(limit.monthly_limit)):
                raise ApiError(
                    "MONTHLY_LIMIT_EXCEEDED",
                    "Le plafond mensuel est depasse.",
                    422,
                )
