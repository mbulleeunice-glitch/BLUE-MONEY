import secrets
import uuid
from datetime import datetime, timezone

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import JSONB

from app.extensions import db


JSON_TYPE = db.JSON().with_variant(JSONB(), "postgresql")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _new_business_reference(prefix: str) -> str:
    year = datetime.now(timezone.utc).year
    return f"BM-{prefix}-{year}-{secrets.token_hex(4).upper()}"


def new_user_public_id() -> str:
    return f"BM-USR-{secrets.token_hex(6).upper()}"


def new_wallet_number() -> str:
    return f"BM-WAL-{secrets.token_hex(6).upper()}"


def new_transaction_reference() -> str:
    return _new_business_reference("TXN")


def new_deposit_reference() -> str:
    return _new_business_reference("DEP")


def new_withdrawal_reference() -> str:
    return _new_business_reference("WDR")


class UUIDPrimaryKeyMixin:
    id = db.Column(
        db.Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False,
    )


class CreatedAtMixin:
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=func.now(),
    )


class TimestampMixin(CreatedAtMixin):
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
        server_default=func.now(),
    )
