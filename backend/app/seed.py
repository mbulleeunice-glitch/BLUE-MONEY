from decimal import Decimal

from sqlalchemy import select

from app.extensions import db
from app.models import AgentLocation, AgentProfile, FeeRule, TransactionLimit
from app.models.constants import AgentStatus, RoleCode, TransactionType
from app.models.mixins import utcnow
from app.repositories.user_repository import UserRepository
from app.repositories.wallet_repository import WalletRepository
from app.security.password import hash_password
from app.services.deposit_service import DepositService
from app.services.reference_data import ensure_currency, ensure_reference_data


DEMO_LOCATION = {
    "code": "LOC-DLA-01",
    "name": "Agence de demonstration Douala",
    "address": "Akwa, Douala",
    "city": "Douala",
}

DEMO_USERS = (
    {
        "full_name": "Client Demo",
        "phone": "+237650000001",
        "password": "Secret123!",
        "role": RoleCode.CUSTOMER,
        "opening_balance": Decimal("25000"),
        "tag": "client-one",
    },
    {
        "full_name": "Client Deux",
        "phone": "+237650000002",
        "password": "Secret123!",
        "role": RoleCode.CUSTOMER,
        "opening_balance": Decimal("10000"),
        "tag": "client-two",
    },
    {
        "full_name": "Agent Demo",
        "phone": "+237650000099",
        "password": "Agent123!",
        "role": RoleCode.AGENT,
        "agent_code": "AG-DLA-001",
        "opening_balance": Decimal("0"),
        "tag": "agent",
    },
    {
        "full_name": "Admin Demo",
        "phone": "+237650000000",
        "password": "Admin123!",
        "role": RoleCode.ADMIN,
        "opening_balance": Decimal("0"),
        "tag": "admin",
    },
)


def seed_reference_data() -> None:
    ensure_reference_data()
    currency = ensure_currency()
    _ensure_fee_rules(currency.code)
    _ensure_limits(currency.code)
    _ensure_location()
    db.session.commit()


def seed_demo_data() -> None:
    seed_reference_data()
    users = UserRepository()
    wallets = WalletRepository()
    location = _ensure_location()

    created = {}
    for spec in DEMO_USERS:
        user = users.get_by_phone(spec["phone"])
        if user is None:
            user = users.create(
                full_name=spec["full_name"],
                phone_e164=spec["phone"],
                password_hash=hash_password(spec["password"]),
            )
        users.assign_role(user, spec["role"])

        if spec["role"] == RoleCode.AGENT:
            profile = db.session.get(AgentProfile, user.id)
            if profile is None:
                profile = AgentProfile(
                    user_id=user.id,
                    agent_code=spec["agent_code"],
                    location_id=location.id,
                    status=AgentStatus.ACTIVE,
                    activated_at=utcnow(),
                )
                db.session.add(profile)

        if wallets.get_by_owner(user.id) is None:
            wallets.create_for_user(user.id)

        created[spec["tag"]] = user

    db.session.commit()

    agent = created["agent"]
    for tag in ("client-one", "client-two"):
        spec = next(item for item in DEMO_USERS if item["tag"] == tag)
        _seed_opening_balance(created[tag], agent, spec["opening_balance"], tag)


def _seed_opening_balance(client, agent, amount: Decimal, tag: str) -> None:
    if amount <= 0:
        return
    wallet = WalletRepository().get_by_owner(client.id)
    if wallet is None:
        return
    if WalletRepository().calculate_balance(wallet.id) > 0:
        return

    deposit_service = DepositService()
    request, _ = deposit_service.create_request(
        client,
        amount,
        idempotency_key=f"seed-{tag}-opening-request",
    )
    deposit_service.approve(
        agent,
        request.reference,
        idempotency_key=f"seed-{tag}-opening-approval",
    )


def _ensure_fee_rules(currency_code: str) -> None:
    for transaction_type in (
        TransactionType.DEPOSIT,
        TransactionType.WITHDRAWAL,
        TransactionType.TRANSFER,
    ):
        existing = db.session.scalar(
            select(FeeRule).where(
                FeeRule.transaction_type == transaction_type,
                FeeRule.currency_code == currency_code,
                FeeRule.is_active.is_(True),
            )
        )
        if existing is None:
            db.session.add(
                FeeRule(
                    transaction_type=transaction_type,
                    currency_code=currency_code,
                    fixed_fee=Decimal("0"),
                    percentage_fee=Decimal("0"),
                    min_fee=Decimal("0"),
                    max_fee=None,
                    is_active=True,
                )
            )


def _ensure_limits(currency_code: str) -> None:
    for transaction_type in (
        TransactionType.DEPOSIT,
        TransactionType.WITHDRAWAL,
        TransactionType.TRANSFER,
    ):
        existing = db.session.scalar(
            select(TransactionLimit).where(
                TransactionLimit.role_code == RoleCode.CUSTOMER,
                TransactionLimit.transaction_type == transaction_type,
                TransactionLimit.currency_code == currency_code,
                TransactionLimit.is_active.is_(True),
            )
        )
        if existing is None:
            db.session.add(
                TransactionLimit(
                    role_code=RoleCode.CUSTOMER,
                    transaction_type=transaction_type,
                    currency_code=currency_code,
                    min_amount=Decimal("100"),
                    max_amount=Decimal("1000000"),
                    daily_limit=Decimal("5000000"),
                    monthly_limit=Decimal("20000000"),
                    is_active=True,
                )
            )


def _ensure_location() -> AgentLocation:
    location = db.session.scalar(
        select(AgentLocation).where(AgentLocation.code == DEMO_LOCATION["code"])
    )
    if location is None:
        location = AgentLocation(**DEMO_LOCATION, is_active=True)
        db.session.add(location)
        db.session.flush()
    return location
