import hashlib
import json

from sqlalchemy import select

from app.extensions import db
from app.models import AuditLog, IdempotencyKey, LedgerEntry, Transaction, TransactionStatusHistory
from app.models.constants import TransactionStatus
from app.models.mixins import utcnow
from app.repositories.transaction_repository import TransactionRepository
from app.utils.errors import ApiError

MAX_IDEMPOTENCY_KEY_LENGTH = 128


def validate_idempotency_key(key) -> str:
    if not isinstance(key, str) or not key.strip():
        raise ApiError(
            "INVALID_IDEMPOTENCY_KEY",
            "Une cle d'idempotence est requise pour cette operation financiere.",
            422,
        )
    cleaned = key.strip()
    if len(cleaned) > MAX_IDEMPOTENCY_KEY_LENGTH:
        raise ApiError("INVALID_IDEMPOTENCY_KEY", "La cle d'idempotence est trop longue.", 422)
    return cleaned


def hash_request(payload: dict) -> str:
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def find_replay(actor_user_id, key: str, payload: dict) -> IdempotencyKey | None:
    record = db.session.scalar(select(IdempotencyKey).where(IdempotencyKey.key == key))
    if record is None:
        return None
    if record.actor_user_id != actor_user_id or record.request_hash != hash_request(payload):
        raise ApiError(
            "IDEMPOTENCY_CONFLICT",
            "Cette cle d'idempotence a deja ete utilisee avec des donnees differentes.",
            409,
        )
    return record


def store_idempotency(
    actor_user_id,
    key: str,
    payload: dict,
    response_status: int,
    response_body: dict,
    transaction_id=None,
) -> IdempotencyKey:
    record = IdempotencyKey(
        actor_user_id=actor_user_id,
        key=key,
        request_hash=hash_request(payload),
        response_status=response_status,
        response_body=response_body,
        transaction_id=transaction_id,
    )
    db.session.add(record)
    return record


def replay_transaction(record: IdempotencyKey) -> Transaction:
    if record.transaction_id is None:
        raise ApiError(
            "IDEMPOTENCY_CONFLICT",
            "Cette cle d'idempotence ne reference aucune transaction.",
            409,
        )
    transaction = db.session.get(Transaction, record.transaction_id)
    if transaction is None:
        raise ApiError("IDEMPOTENCY_CONFLICT", "La transaction d'origine est introuvable.", 409)
    return transaction


def add_ledger_entry(transaction: Transaction, account, direction: str, amount) -> LedgerEntry:
    entry = LedgerEntry(
        transaction=transaction,
        ledger_account_id=account.id,
        direction=direction,
        amount=amount,
    )
    db.session.add(entry)
    return entry


def verify_transaction_balanced(transaction: Transaction) -> None:
    debit, credit = TransactionRepository().ledger_totals(transaction.id)
    if debit != credit or debit <= 0:
        raise ApiError(
            "LEDGER_UNBALANCED",
            "Les ecritures comptables de cette operation ne sont pas equilibrees.",
            500,
        )


def add_status_history(
    transaction: Transaction,
    old_status: str | None,
    new_status: str,
    changed_by,
    reason: str | None = None,
) -> TransactionStatusHistory:
    history = TransactionStatusHistory(
        transaction=transaction,
        old_status=old_status,
        new_status=new_status,
        changed_by=changed_by.id if changed_by is not None else None,
        reason=reason,
    )
    db.session.add(history)
    return history


def complete_transaction(transaction: Transaction, changed_by) -> None:
    old_status = transaction.status
    transaction.status = TransactionStatus.COMPLETED
    transaction.completed_at = utcnow()
    add_status_history(
        transaction,
        old_status,
        TransactionStatus.COMPLETED,
        changed_by,
        reason="Operation finalisee",
    )


def record_audit(
    actor_user_id,
    action: str,
    entity_type: str,
    entity_id=None,
    before_data: dict | None = None,
    after_data: dict | None = None,
) -> AuditLog:
    audit = AuditLog(
        actor_user_id=actor_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        before_data=before_data,
        after_data=after_data,
    )
    db.session.add(audit)
    return audit
