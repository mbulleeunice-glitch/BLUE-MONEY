"""Controlled values used by the BLUE-MONEY data model.

The values are stored as text columns with CHECK constraints instead of
PostgreSQL native ENUM types. This keeps the schema portable to the SQLite
database used by the automated tests while preserving the same integrity
rules on PostgreSQL.
"""


class AccountStatus:
    PENDING = "PENDING"
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    CLOSED = "CLOSED"

    ALL = (PENDING, ACTIVE, SUSPENDED, CLOSED)


class WalletStatus:
    PENDING = "PENDING"
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    CLOSED = "CLOSED"

    ALL = (PENDING, ACTIVE, SUSPENDED, CLOSED)


class TransactionType:
    DEPOSIT = "DEPOSIT"
    WITHDRAWAL = "WITHDRAWAL"
    TRANSFER = "TRANSFER"
    ADJUSTMENT = "ADJUSTMENT"
    REFUND = "REFUND"

    ALL = (DEPOSIT, WITHDRAWAL, TRANSFER, ADJUSTMENT, REFUND)


class TransactionStatus:
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"

    ALL = (PENDING, PROCESSING, COMPLETED, FAILED, CANCELLED)


class RequestStatus:
    CREATED = "CREATED"
    SUBMITTED = "SUBMITTED"
    APPROVED = "APPROVED"
    COMPLETED = "COMPLETED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"

    ALL = (CREATED, SUBMITTED, APPROVED, COMPLETED, REJECTED, EXPIRED, CANCELLED)


class LedgerDirection:
    DEBIT = "DEBIT"
    CREDIT = "CREDIT"

    ALL = (DEBIT, CREDIT)


class LedgerAccountType:
    WALLET = "WALLET"
    CASH = "CASH"
    FEES = "FEES"
    SETTLEMENT = "SETTLEMENT"
    EXTERNAL = "EXTERNAL"

    ALL = (WALLET, CASH, FEES, SETTLEMENT, EXTERNAL)


class AgentStatus:
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    SUSPENDED = "SUSPENDED"

    ALL = (ACTIVE, INACTIVE, SUSPENDED)


class NotificationStatus:
    PENDING = "PENDING"
    SENT = "SENT"
    FAILED = "FAILED"

    ALL = (PENDING, SENT, FAILED)


class DisputeStatus:
    OPEN = "OPEN"
    UNDER_REVIEW = "UNDER_REVIEW"
    RESOLVED = "RESOLVED"
    REJECTED = "REJECTED"
    CLOSED = "CLOSED"

    ALL = (OPEN, UNDER_REVIEW, RESOLVED, REJECTED, CLOSED)


class RoleCode:
    CUSTOMER = "CUSTOMER"
    AGENT = "AGENT"
    ADMIN = "ADMIN"
    SUPERVISOR = "SUPERVISOR"

    ALL = (CUSTOMER, AGENT, ADMIN, SUPERVISOR)


def in_check(column: str, values: tuple[str, ...]) -> str:
    """Build a portable CHECK expression for a closed list of strings."""
    joined = ", ".join(f"'{value}'" for value in values)
    return f"{column} IN ({joined})"
