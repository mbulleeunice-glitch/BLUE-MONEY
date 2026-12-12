from decimal import Decimal

from sqlalchemy import case, func, select

from app.extensions import db
from app.models import LedgerAccount, LedgerEntry, Wallet, WalletBalanceCache
from app.models.constants import LedgerDirection, WalletStatus
from app.models.mixins import utcnow
from app.services.reference_data import ensure_balance_cache, ensure_currency, ensure_wallet_account
from app.utils.errors import ApiError


class WalletRepository:
    def get_by_owner(self, user_id) -> Wallet | None:
        statement = (
            select(Wallet)
            .where(Wallet.owner_user_id == user_id, Wallet.wallet_status != WalletStatus.CLOSED)
            .order_by(Wallet.created_at)
        )
        return db.session.scalars(statement).first()

    def get_by_number(self, wallet_number: str) -> Wallet | None:
        return db.session.scalar(select(Wallet).where(Wallet.wallet_number == wallet_number))

    def get_by_id(self, wallet_id) -> Wallet | None:
        return db.session.get(Wallet, wallet_id)

    def create_for_user(
        self,
        user_id,
        currency_code: str = "XAF",
        wallet_status: str = WalletStatus.ACTIVE,
    ) -> Wallet:
        currency = ensure_currency(currency_code)
        wallet = Wallet(
            owner_user_id=user_id,
            currency_code=currency.code,
            wallet_status=wallet_status,
        )
        db.session.add(wallet)
        db.session.flush()
        ensure_wallet_account(wallet)
        ensure_balance_cache(wallet)
        db.session.flush()
        return wallet

    def lock_by_ids(self, wallet_ids: list) -> list[Wallet]:
        unique_ids = sorted(set(wallet_ids))
        statement = (
            select(Wallet)
            .where(Wallet.id.in_(unique_ids))
            .order_by(Wallet.id)
            .with_for_update()
        )
        return list(db.session.scalars(statement).all())

    def lock_by_id(self, wallet_id) -> Wallet | None:
        statement = select(Wallet).where(Wallet.id == wallet_id).with_for_update()
        return db.session.scalar(statement)

    def calculate_balance(self, wallet_id) -> Decimal:
        credit = func.coalesce(
            func.sum(
                case(
                    (LedgerEntry.direction == LedgerDirection.CREDIT, LedgerEntry.amount),
                    else_=0,
                )
            ),
            0,
        )
        debit = func.coalesce(
            func.sum(
                case(
                    (LedgerEntry.direction == LedgerDirection.DEBIT, LedgerEntry.amount),
                    else_=0,
                )
            ),
            0,
        )
        statement = (
            select(credit - debit)
            .select_from(LedgerEntry)
            .join(LedgerAccount, LedgerAccount.id == LedgerEntry.ledger_account_id)
            .where(LedgerAccount.owner_wallet_id == wallet_id)
        )
        value = db.session.scalar(statement)
        if value is None:
            return Decimal("0")
        if isinstance(value, Decimal):
            return value
        return Decimal(str(value))

    def refresh_balance(self, wallet: Wallet) -> WalletBalanceCache:
        cache = ensure_balance_cache(wallet)
        # Lock the cache row in PostgreSQL. SQLite ignores FOR UPDATE, but the
        # test-suite still verifies the service-level invariants.
        cache = db.session.scalar(
            select(WalletBalanceCache)
            .where(WalletBalanceCache.wallet_id == wallet.id)
            .with_for_update()
        ) or cache

        balance = self.calculate_balance(wallet.id)
        if balance < 0:
            raise ApiError(
                "INSUFFICIENT_FUNDS",
                "Le solde disponible est insuffisant pour cette operation.",
                409,
            )
        cache.balance = balance
        cache.updated_at = utcnow()
        db.session.flush()
        return cache

    def to_public_dict(self, wallet: Wallet) -> dict:
        from app.services.money import format_amount

        decimal_places = wallet.currency.decimal_places if wallet.currency else 0
        cache = wallet.balance_cache
        balance = cache.balance if cache is not None else self.calculate_balance(wallet.id)
        return {
            "id": str(wallet.id),
            "wallet_number": wallet.wallet_number,
            "currency": wallet.currency_code,
            "status": wallet.wallet_status,
            "balance": format_amount(balance, decimal_places),
        }
