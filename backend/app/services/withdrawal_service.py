from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Transaction, WithdrawalRequest
from app.models.constants import (
    LedgerAccountType,
    LedgerDirection,
    RequestStatus,
    TransactionStatus,
    TransactionType,
    WalletStatus,
)
from app.models.mixins import utcnow
from app.repositories.transaction_repository import TransactionRepository
from app.repositories.wallet_repository import WalletRepository
from app.security.permissions import require_active_user, require_agent_or_admin
from app.services.fee_service import FeeService
from app.services.financial_helpers import (
    add_ledger_entry,
    add_status_history,
    complete_transaction,
    find_replay,
    record_audit,
    replay_transaction,
    store_idempotency,
    validate_idempotency_key,
    verify_transaction_balanced,
)
from app.services.limit_service import LimitService
from app.services.money import format_amount, normalize_amount
from app.services.reference_data import ensure_currency, ensure_system_account, ensure_wallet_account
from app.utils.errors import ApiError


class WithdrawalService:
    def __init__(self):
        self.wallets = WalletRepository()
        self.transactions = TransactionRepository()
        self.fees = FeeService()
        self.limits = LimitService()

    def create_request(self, actor, amount, idempotency_key: str | None = None):
        key = validate_idempotency_key(idempotency_key) if idempotency_key else None
        payload: dict = {}
        try:
            require_active_user(actor)
            wallet = self.wallets.get_by_owner(actor.id)
            if wallet is None:
                raise ApiError("WALLET_NOT_FOUND", "Aucun portefeuille n'est associe a ce compte.", 404)
            if wallet.wallet_status != WalletStatus.ACTIVE:
                raise ApiError("WALLET_INACTIVE", "Votre portefeuille n'est pas actif.", 409)

            currency = ensure_currency(wallet.currency_code)
            normalized_amount = normalize_amount(amount, currency)
            payload = {
                "type": "WITHDRAWAL_REQUEST",
                "customer_user_id": str(actor.id),
                "amount": str(normalized_amount),
            }

            if key is not None:
                replay = find_replay(actor.id, key, payload)
                if replay is not None:
                    reference = (replay.response_body or {}).get("reference")
                    existing = self._get_request_by_reference(reference) if reference else None
                    if existing is None:
                        raise ApiError(
                            "IDEMPOTENCY_CONFLICT",
                            "La demande de retrait d'origine est introuvable.",
                            409,
                        )
                    db.session.rollback()
                    return existing, True

            self.limits.validate(wallet, TransactionType.WITHDRAWAL, normalized_amount)
            available = self.wallets.calculate_balance(wallet.id)
            if available < normalized_amount:
                raise ApiError(
                    "INSUFFICIENT_FUNDS",
                    "Le solde disponible est insuffisant pour ce retrait.",
                    409,
                )

            request = WithdrawalRequest(
                customer_wallet_id=wallet.id,
                amount=normalized_amount,
                status=RequestStatus.SUBMITTED,
            )
            db.session.add(request)
            db.session.flush()

            if key is not None:
                store_idempotency(
                    actor.id,
                    key,
                    payload,
                    201,
                    {"reference": request.reference, "type": "WITHDRAWAL_REQUEST"},
                )

            db.session.commit()
            return request, False
        except ApiError:
            db.session.rollback()
            raise
        except IntegrityError:
            db.session.rollback()
            if key is not None and payload:
                replay = find_replay(actor.id, key, payload)
                if replay is not None:
                    reference = (replay.response_body or {}).get("reference")
                    existing = self._get_request_by_reference(reference) if reference else None
                    if existing is not None:
                        return existing, True
            raise ApiError(
                "WITHDRAWAL_REQUEST_CONFLICT",
                "La demande de retrait n'a pas pu etre enregistree. Veuillez reessayer.",
                409,
            ) from None
        except Exception:
            db.session.rollback()
            raise

    def approve(self, agent, reference: str, idempotency_key: str):
        key = validate_idempotency_key(idempotency_key)
        payload = {
            "type": "WITHDRAWAL_APPROVE",
            "agent_user_id": str(agent.id),
            "reference": reference,
        }

        try:
            require_agent_or_admin(agent)

            replay = find_replay(agent.id, key, payload)
            if replay is not None:
                transaction = replay_transaction(replay)
                db.session.rollback()
                return transaction, True

            request = db.session.scalar(
                select(WithdrawalRequest)
                .where(WithdrawalRequest.reference == reference)
                .with_for_update()
            )
            if request is None:
                raise ApiError("WITHDRAWAL_NOT_FOUND", "La demande de retrait est introuvable.", 404)
            if request.status == RequestStatus.COMPLETED and request.transaction_id is not None:
                transaction = db.session.get(Transaction, request.transaction_id)
                if transaction is not None:
                    db.session.rollback()
                    return transaction, True
            if request.status not in (RequestStatus.SUBMITTED, RequestStatus.APPROVED):
                raise ApiError(
                    "INVALID_REQUEST_STATUS",
                    "Cette demande de retrait ne peut plus etre approuvee.",
                    409,
                )

            wallet = self.wallets.lock_by_id(request.customer_wallet_id)
            if wallet is None:
                raise ApiError("WALLET_NOT_FOUND", "Le portefeuille du client est introuvable.", 404)
            if wallet.wallet_status != WalletStatus.ACTIVE:
                raise ApiError("WALLET_INACTIVE", "Le portefeuille du client n'est pas actif.", 409)

            currency = ensure_currency(wallet.currency_code)
            amount = request.amount
            self.limits.validate(wallet, TransactionType.WITHDRAWAL, amount)
            fee = self.fees.calculate(TransactionType.WITHDRAWAL, amount, currency)

            available = self.wallets.calculate_balance(wallet.id)
            if available < amount + fee:
                raise ApiError(
                    "INSUFFICIENT_FUNDS",
                    "Le solde disponible est insuffisant pour ce retrait.",
                    409,
                )

            transaction = Transaction(
                type=TransactionType.WITHDRAWAL,
                status=TransactionStatus.PENDING,
                currency_code=currency.code,
                amount=amount,
                fee_amount=fee,
                sender_wallet_id=wallet.id,
                receiver_wallet_id=None,
                initiated_by=agent.id,
                description=f"Retrait {request.reference}",
            )
            db.session.add(transaction)
            db.session.flush()
            add_status_history(transaction, None, TransactionStatus.PENDING, agent)
            transaction.status = TransactionStatus.PROCESSING
            add_status_history(
                transaction,
                TransactionStatus.PENDING,
                TransactionStatus.PROCESSING,
                agent,
            )

            cash_account = ensure_system_account(
                "SYS-CASH-XAF",
                LedgerAccountType.CASH,
                currency.code,
            )
            wallet_account = ensure_wallet_account(wallet)
            add_ledger_entry(
                transaction,
                wallet_account,
                LedgerDirection.DEBIT,
                amount + fee,
            )
            add_ledger_entry(
                transaction,
                cash_account,
                LedgerDirection.CREDIT,
                amount,
            )
            if fee > 0:
                fee_account = ensure_system_account(
                    "SYS-FEES-XAF",
                    LedgerAccountType.FEES,
                    currency.code,
                )
                add_ledger_entry(transaction, fee_account, LedgerDirection.CREDIT, fee)

            db.session.flush()
            verify_transaction_balanced(transaction)
            self.wallets.refresh_balance(wallet)
            complete_transaction(transaction, agent)

            request.status = RequestStatus.COMPLETED
            request.approved_at = utcnow()
            request.agent_user_id = agent.id
            request.transaction_id = transaction.id

            response_body = self.transactions.to_public_dict(transaction)
            record_audit(
                agent.id,
                "WITHDRAWAL_COMPLETED",
                "withdrawal_request",
                request.id,
                after_data=response_body,
            )
            store_idempotency(
                agent.id,
                key,
                payload,
                201,
                response_body,
                transaction.id,
            )

            db.session.commit()
            return transaction, False
        except ApiError:
            db.session.rollback()
            raise
        except IntegrityError:
            db.session.rollback()
            replay = find_replay(agent.id, key, payload)
            if replay is not None:
                return replay_transaction(replay), True
            raise ApiError(
                "WITHDRAWAL_CONFLICT",
                "Le retrait n'a pas pu etre finalise. Veuillez reessayer.",
                409,
            ) from None
        except Exception:
            db.session.rollback()
            raise

    def _get_request_by_reference(self, reference: str | None) -> WithdrawalRequest | None:
        if not reference:
            return None
        return db.session.scalar(
            select(WithdrawalRequest).where(WithdrawalRequest.reference == reference)
        )

    def to_public_dict(self, request: WithdrawalRequest) -> dict:
        wallet = request.customer_wallet
        decimal_places = wallet.currency.decimal_places if wallet and wallet.currency else 0
        owner = wallet.owner if wallet is not None else None
        return {
            "reference": request.reference,
            "type": "WITHDRAWAL",
            "amount": format_amount(request.amount, decimal_places),
            "currency": wallet.currency_code if wallet else None,
            "status": request.status,
            "wallet_number": wallet.wallet_number if wallet else None,
            "customer_phone": owner.phone_e164 if owner is not None else None,
            "customer_name": owner.full_name if owner is not None else None,
            "requested_at": request.requested_at.isoformat() if request.requested_at else None,
            "approved_at": request.approved_at.isoformat() if request.approved_at else None,
            "transaction_reference": (
                request.transaction.reference if request.transaction is not None else None
            ),
        }
