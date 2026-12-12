from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import LedgerEntry, Transaction
from app.models.constants import (
    AgentStatus,
    TransactionStatus,
    TransactionType,
    WalletStatus,
)
from app.repositories.transaction_repository import TransactionRepository
from app.repositories.user_repository import UserRepository
from app.repositories.wallet_repository import WalletRepository
from app.security.password import hash_password
from app.seed import seed_demo_data
from app.services.deposit_service import DepositService
from app.services.transfer_service import TransferService
from app.services.withdrawal_service import WithdrawalService
from app.utils.errors import ApiError


@pytest.fixture
def demo(app):
    seed_demo_data()
    return app


def user(phone):
    return UserRepository().get_by_phone(phone)


def wallet(phone):
    current_user = user(phone)
    return WalletRepository().get_by_owner(current_user.id)


def balance(phone) -> Decimal:
    return WalletRepository().calculate_balance(wallet(phone).id)


def test_seed_creates_accounts_wallets_and_balances(demo):
    assert user("+237650000001").has_role("CUSTOMER")
    assert user("+237650000099").has_role("AGENT")
    assert user("+237650000000").has_role("ADMIN")
    assert wallet("+237650000001") is not None
    assert balance("+237650000001") == Decimal("25000")
    assert balance("+237650000002") == Decimal("10000")


def test_transfer_updates_both_wallets_and_is_idempotent(demo):
    sender = user("+237650000001")
    service = TransferService()

    transaction, replayed = service.transfer(
        sender,
        "+237650000002",
        "1500",
        "transfer-test-1",
    )

    assert replayed is False
    assert transaction.status == TransactionStatus.COMPLETED
    assert balance("+237650000001") == Decimal("23500")
    assert balance("+237650000002") == Decimal("11500")

    replayed_transaction, replayed = service.transfer(
        sender,
        "+237650000002",
        "1500",
        "transfer-test-1",
    )

    assert replayed is True
    assert replayed_transaction.reference == transaction.reference
    assert balance("+237650000001") == Decimal("23500")
    assert balance("+237650000002") == Decimal("11500")


def test_transfer_rejects_same_key_with_different_payload(demo):
    sender = user("+237650000001")
    service = TransferService()
    service.transfer(sender, "+237650000002", "1500", "transfer-test-conflict")

    with pytest.raises(ApiError) as error:
        service.transfer(sender, "+237650000002", "1600", "transfer-test-conflict")

    assert error.value.code == "IDEMPOTENCY_CONFLICT"
    assert balance("+237650000001") == Decimal("23500")


def test_transfer_with_insufficient_funds_leaves_no_partial_data(demo):
    sender = user("+237650000001")
    service = TransferService()
    before = balance("+237650000001")

    with pytest.raises(ApiError) as error:
        service.transfer(sender, "+237650000002", "999999", "transfer-test-insufficient")

    assert error.value.code == "INSUFFICIENT_FUNDS"
    assert balance("+237650000001") == before
    assert TransactionRepository().get_idempotency("transfer-test-insufficient") is None


def test_two_transfers_cannot_spend_the_same_balance(demo):
    sender = user("+237650000001")
    service = TransferService()
    service.transfer(sender, "+237650000002", "20000", "transfer-test-first")

    with pytest.raises(ApiError) as error:
        service.transfer(sender, "+237650000002", "10000", "transfer-test-second")

    assert error.value.code == "INSUFFICIENT_FUNDS"
    assert balance("+237650000001") == Decimal("5000")


def test_deposit_approval_credits_once(demo):
    client = user("+237650000002")
    agent = user("+237650000099")
    service = DepositService()

    request, _ = service.create_request(client, "5000", "deposit-request-1")
    transaction, replayed = service.approve(agent, request.reference, "deposit-approval-1")

    assert replayed is False
    assert transaction.status == TransactionStatus.COMPLETED
    assert balance("+237650000002") == Decimal("15000")

    same_transaction, replayed = service.approve(agent, request.reference, "deposit-approval-1")
    assert replayed is True
    assert same_transaction.reference == transaction.reference
    assert balance("+237650000002") == Decimal("15000")


def test_withdrawal_approval_debits_once(demo):
    client = user("+237650000001")
    agent = user("+237650000099")
    service = WithdrawalService()

    request, _ = service.create_request(client, "3000", "withdrawal-request-1")
    transaction, replayed = service.approve(agent, request.reference, "withdrawal-approval-1")

    assert replayed is False
    assert transaction.status == TransactionStatus.COMPLETED
    assert balance("+237650000001") == Decimal("22000")

    same_transaction, replayed = service.approve(agent, request.reference, "withdrawal-approval-1")
    assert replayed is True
    assert same_transaction.reference == transaction.reference
    assert balance("+237650000001") == Decimal("22000")


def test_withdrawal_above_balance_is_rejected(demo):
    client = user("+237650000002")
    service = WithdrawalService()

    with pytest.raises(ApiError) as error:
        service.create_request(client, "50000", "withdrawal-request-too-high")

    assert error.value.code == "INSUFFICIENT_FUNDS"


def test_inactive_agent_cannot_approve_a_deposit(demo):
    client = user("+237650000002")
    agent = user("+237650000099")
    agent.agent_profile.status = AgentStatus.INACTIVE
    db.session.commit()
    request, _ = DepositService().create_request(client, "1000", "deposit-request-inactive-agent")

    with pytest.raises(ApiError) as error:
        DepositService().approve(agent, request.reference, "deposit-approval-inactive-agent")

    assert error.value.code == "FORBIDDEN"
    assert balance("+237650000002") == Decimal("10000")


def test_completed_transactions_have_balanced_ledger(demo):
    repository = TransactionRepository()
    transactions = db.session.scalars(
        db.select(Transaction).where(Transaction.status == TransactionStatus.COMPLETED)
    ).all()

    assert transactions
    for transaction in transactions:
        debit, credit = repository.ledger_totals(transaction.id)
        assert debit == credit
        assert debit > 0


def test_negative_amount_is_rejected_by_database(demo):
    current_user = user("+237650000001")
    transaction = Transaction(
        type=TransactionType.ADJUSTMENT,
        status=TransactionStatus.PENDING,
        currency_code="XAF",
        amount=Decimal("-1"),
        fee_amount=Decimal("0"),
        initiated_by=current_user.id,
    )
    db.session.add(transaction)

    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_unknown_wallet_is_rejected_by_database(demo):
    current_user = user("+237650000001")
    sender_wallet = wallet("+237650000001")
    transaction = Transaction(
        type=TransactionType.TRANSFER,
        status=TransactionStatus.PENDING,
        currency_code="XAF",
        amount=Decimal("1000"),
        fee_amount=Decimal("0"),
        sender_wallet_id=sender_wallet.id,
        receiver_wallet_id=uuid4(),
        initiated_by=current_user.id,
    )
    db.session.add(transaction)

    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_duplicate_phone_is_rejected_by_database(app):
    repository = UserRepository()
    repository.create(
        full_name="Premier Client",
        phone_e164="+237650000123",
        password_hash=hash_password("Secret123!"),
    )
    db.session.commit()

    with pytest.raises(IntegrityError):
        repository.create(
            full_name="Deuxieme Client",
            phone_e164="+237650000123",
            password_hash=hash_password("Secret123!"),
        )
    db.session.rollback()


def test_ledger_entries_are_immutable(demo):
    entry = db.session.scalars(db.select(LedgerEntry)).first()
    assert entry is not None

    entry.amount = entry.amount + Decimal("1")
    with pytest.raises(ValueError):
        db.session.flush()
    db.session.rollback()


def test_suspended_receiver_wallet_is_rejected(demo):
    receiver = user("+237650000002")
    receiver_wallet = wallet("+237650000002")
    receiver_wallet.wallet_status = WalletStatus.SUSPENDED
    db.session.commit()

    with pytest.raises(ApiError) as error:
        TransferService().transfer(
            user("+237650000001"),
            receiver.phone_e164,
            "1000",
            "transfer-suspended-wallet",
        )

    assert error.value.code == "RECIPIENT_WALLET_INACTIVE"
    assert balance("+237650000001") == Decimal("25000")
