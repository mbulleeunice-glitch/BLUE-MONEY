from app.extensions import db
from app.models import Currency, LedgerAccount, Role, Wallet, WalletBalanceCache
from app.models.constants import LedgerAccountType, RoleCode


DEFAULT_ROLES = (
    (RoleCode.CUSTOMER, "Client"),
    (RoleCode.AGENT, "Agent de service"),
    (RoleCode.ADMIN, "Administrateur"),
    (RoleCode.SUPERVISOR, "Superviseur"),
)

SYSTEM_ACCOUNTS = (
    ("SYS-CASH-XAF", LedgerAccountType.CASH),
    ("SYS-FEES-XAF", LedgerAccountType.FEES),
    ("SYS-SETTLEMENT-XAF", LedgerAccountType.SETTLEMENT),
    ("SYS-EXTERNAL-XAF", LedgerAccountType.EXTERNAL),
)


def ensure_currency(code: str = "XAF", name: str = "Franc CFA (XAF)", decimal_places: int = 0) -> Currency:
    currency = db.session.get(Currency, code)
    if currency is None:
        currency = Currency(code=code, name=name, decimal_places=decimal_places, is_active=True)
        db.session.add(currency)
        db.session.flush()
    return currency


def ensure_role(code: str, label: str | None = None) -> Role:
    role = db.session.scalar(db.select(Role).where(Role.code == code))
    if role is None:
        role = Role(code=code, label=label or code.replace("_", " ").title())
        db.session.add(role)
        db.session.flush()
    return role


def ensure_system_account(
    code: str,
    account_type: str,
    currency_code: str = "XAF",
) -> LedgerAccount:
    account = db.session.scalar(db.select(LedgerAccount).where(LedgerAccount.code == code))
    if account is None:
        ensure_currency(currency_code)
        account = LedgerAccount(
            code=code,
            account_type=account_type,
            owner_wallet_id=None,
            currency_code=currency_code,
            is_active=True,
        )
        db.session.add(account)
        db.session.flush()
    return account


def ensure_wallet_account(wallet: Wallet) -> LedgerAccount:
    if wallet.ledger_account is not None:
        return wallet.ledger_account

    account = LedgerAccount(
        code=f"WALLET-{wallet.wallet_number}",
        account_type=LedgerAccountType.WALLET,
        owner_wallet=wallet,
        currency_code=wallet.currency_code,
        is_active=True,
    )
    db.session.add(account)
    db.session.flush()
    return account


def ensure_balance_cache(wallet: Wallet) -> WalletBalanceCache:
    if wallet.balance_cache is not None:
        return wallet.balance_cache

    cache = WalletBalanceCache(wallet=wallet, balance=0)
    db.session.add(cache)
    db.session.flush()
    return cache


def ensure_reference_data() -> None:
    """Create the minimum reference data required by the application."""
    ensure_currency()
    for code, label in DEFAULT_ROLES:
        ensure_role(code, label)
    for code, account_type in SYSTEM_ACCOUNTS:
        ensure_system_account(code, account_type, "XAF")
