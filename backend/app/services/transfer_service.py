from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Transaction
from app.models.constants import (
    AccountStatus,
    LedgerAccountType,
    LedgerDirection,
    TransactionStatus,
    TransactionType,
    WalletStatus,
)
from app.repositories.transaction_repository import TransactionRepository
from app.repositories.user_repository import UserRepository
from app.repositories.wallet_repository import WalletRepository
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
from app.services.money import normalize_amount
from app.services.reference_data import ensure_currency, ensure_system_account, ensure_wallet_account
from app.utils.errors import ApiError
from app.utils.phone import normalize_phone


class TransferService:
    def __init__(self):
        self.users = UserRepository()
        self.wallets = WalletRepository()
        self.transactions = TransactionRepository()
        self.fees = FeeService()
        self.limits = LimitService()

    def transfer(
        self,
        actor,
        receiver_phone: str,
        amount,
        idempotency_key: str,
        description: str | None = None,
    ):
        key = validate_idempotency_key(idempotency_key)
        normalized_receiver = normalize_phone(receiver_phone)
        cleaned_description = (description or "").strip() or None
        if cleaned_description is not None and len(cleaned_description) > 255:
            raise ApiError("INVALID_DESCRIPTION", "La description est trop longue.", 422)

        payload: dict = {}
        try:
            if actor.account_status != AccountStatus.ACTIVE:
                raise ApiError("ACCOUNT_INACTIVE", "Ce compte n'est pas actif.", 403)

            sender_wallet = self.wallets.get_by_owner(actor.id)
            if sender_wallet is None:
                raise ApiError("WALLET_NOT_FOUND", "Aucun portefeuille n'est associe a ce compte.", 404)

            receiver = self.users.get_by_phone(normalized_receiver)
            if receiver is None:
                raise ApiError("RECIPIENT_NOT_FOUND", "Le destinataire est introuvable.", 404)
            if receiver.account_status != AccountStatus.ACTIVE:
                raise ApiError("RECIPIENT_INACTIVE", "Le compte du destinataire n'est pas actif.", 409)

            receiver_wallet = self.wallets.get_by_owner(receiver.id)
            if receiver_wallet is None:
                raise ApiError(
                    "RECIPIENT_WALLET_NOT_FOUND",
                    "Le destinataire ne possede pas de portefeuille actif.",
                    404,
                )
            if sender_wallet.id == receiver_wallet.id:
                raise ApiError(
                    "SAME_WALLET",
                    "Le portefeuille source et le portefeuille destinataire doivent etre differents.",
                    422,
                )
            if sender_wallet.currency_code != receiver_wallet.currency_code:
                raise ApiError(
                    "CURRENCY_MISMATCH",
                    "Les portefeuilles source et destinataire doivent utiliser la meme devise.",
                    422,
                )

            currency = ensure_currency(sender_wallet.currency_code)
            normalized_amount = normalize_amount(amount, currency)
            payload = {
                "type": TransactionType.TRANSFER,
                "sender_user_id": str(actor.id),
                "receiver_phone": normalized_receiver,
                "amount": str(normalized_amount),
                "description": cleaned_description or "",
            }

            replay = find_replay(actor.id, key, payload)
            if replay is not None:
                transaction = replay_transaction(replay)
                db.session.rollback()
                return transaction, True

            self.limits.validate(sender_wallet, TransactionType.TRANSFER, normalized_amount)
            fee = self.fees.calculate(TransactionType.TRANSFER, normalized_amount, currency)

            locked_wallets = self.wallets.lock_by_ids([sender_wallet.id, receiver_wallet.id])
            locked_by_id = {wallet.id: wallet for wallet in locked_wallets}
            sender = locked_by_id.get(sender_wallet.id)
            credited_wallet = locked_by_id.get(receiver_wallet.id)
            if sender is None or credited_wallet is None:
                raise ApiError("WALLET_NOT_FOUND", "Un portefeuille est introuvable.", 404)
            if sender.wallet_status != WalletStatus.ACTIVE:
                raise ApiError("WALLET_INACTIVE", "Votre portefeuille n'est pas actif.", 409)
            if credited_wallet.wallet_status != WalletStatus.ACTIVE:
                raise ApiError("RECIPIENT_WALLET_INACTIVE", "Le portefeuille du destinataire n'est pas actif.", 409)

            available = self.wallets.calculate_balance(sender.id)
            if available < normalized_amount + fee:
                raise ApiError(
                    "INSUFFICIENT_FUNDS",
                    "Le solde disponible est insuffisant pour ce transfert.",
                    409,
                )

            transaction = Transaction(
                type=TransactionType.TRANSFER,
                status=TransactionStatus.PENDING,
                currency_code=currency.code,
                amount=normalized_amount,
                fee_amount=fee,
                sender_wallet_id=sender.id,
                receiver_wallet_id=credited_wallet.id,
                initiated_by=actor.id,
                idempotency_key=key,
                description=cleaned_description,
            )
            db.session.add(transaction)
            db.session.flush()
            add_status_history(transaction, None, TransactionStatus.PENDING, actor)

            transaction.status = TransactionStatus.PROCESSING
            add_status_history(
                transaction,
                TransactionStatus.PENDING,
                TransactionStatus.PROCESSING,
                actor,
            )

            sender_account = ensure_wallet_account(sender)
            receiver_account = ensure_wallet_account(credited_wallet)
            add_ledger_entry(
                transaction,
                sender_account,
                LedgerDirection.DEBIT,
                normalized_amount + fee,
            )
            add_ledger_entry(
                transaction,
                receiver_account,
                LedgerDirection.CREDIT,
                normalized_amount,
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

            self.wallets.refresh_balance(sender)
            self.wallets.refresh_balance(credited_wallet)
            complete_transaction(transaction, actor)

            response_body = self.transactions.to_public_dict(transaction)
            record_audit(
                actor.id,
                "TRANSFER_COMPLETED",
                "transaction",
                transaction.id,
                after_data=response_body,
            )
            store_idempotency(
                actor.id,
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
            replay = find_replay(actor.id, key, payload)
            if replay is not None:
                return replay_transaction(replay), True
            raise ApiError(
                "TRANSFER_CONFLICT",
                "Le transfert n'a pas pu etre enregistre. Veuillez reessayer.",
                409,
            ) from None
        except Exception:
            db.session.rollback()
            raise
