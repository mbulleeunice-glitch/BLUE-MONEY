"""SQLAlchemy models for BLUE-MONEY.

Importing this package registers every table on ``db.metadata`` so Alembic
can generate and apply migrations.
"""

from app.models.agent import AgentLocation, AgentProfile
from app.models.audit import AuditLog, Dispute, Notification
from app.models.finance import FeeRule, TransactionLimit
from app.models.ledger import LedgerAccount, LedgerEntry
from app.models.requests import DepositRequest, WithdrawalRequest
from app.models.transaction import IdempotencyKey, Transaction, TransactionStatusHistory
from app.models.user import Role, User, UserRole
from app.models.wallet import Currency, Wallet, WalletBalanceCache

__all__ = [
    "AgentLocation",
    "AgentProfile",
    "AuditLog",
    "Currency",
    "DepositRequest",
    "Dispute",
    "FeeRule",
    "IdempotencyKey",
    "LedgerAccount",
    "LedgerEntry",
    "Notification",
    "Role",
    "Transaction",
    "TransactionLimit",
    "TransactionStatusHistory",
    "User",
    "UserRole",
    "Wallet",
    "WalletBalanceCache",
    "WithdrawalRequest",
]
