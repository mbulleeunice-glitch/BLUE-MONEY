from sqlalchemy import CheckConstraint

from app.extensions import db
from app.models.constants import DisputeStatus, NotificationStatus, in_check
from app.models.mixins import CreatedAtMixin, JSON_TYPE, UUIDPrimaryKeyMixin, utcnow


class AuditLog(UUIDPrimaryKeyMixin, CreatedAtMixin, db.Model):
    __tablename__ = "audit_logs"

    actor_user_id = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    action = db.Column(db.String(80), nullable=False, index=True)
    entity_type = db.Column(db.String(64), nullable=False)
    entity_id = db.Column(db.String(64), nullable=True, index=True)
    before_data = db.Column(JSON_TYPE, nullable=True)
    after_data = db.Column(JSON_TYPE, nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)
    user_agent = db.Column(db.String(255), nullable=True)

    actor = db.relationship("User", foreign_keys=[actor_user_id])


class Notification(UUIDPrimaryKeyMixin, CreatedAtMixin, db.Model):
    __tablename__ = "notifications"
    __table_args__ = (
        CheckConstraint(in_check("status", NotificationStatus.ALL), name="status_values"),
    )

    user_id = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    channel = db.Column(db.String(20), nullable=False)
    template_code = db.Column(db.String(80), nullable=False)
    payload = db.Column(JSON_TYPE, nullable=True)
    status = db.Column(
        db.String(20),
        nullable=False,
        default=NotificationStatus.PENDING,
        server_default=NotificationStatus.PENDING,
    )
    sent_at = db.Column(db.DateTime(timezone=True), nullable=True)

    user = db.relationship("User", foreign_keys=[user_id])


class Dispute(UUIDPrimaryKeyMixin, db.Model):
    __tablename__ = "disputes"
    __table_args__ = (
        CheckConstraint(in_check("status", DisputeStatus.ALL), name="status_values"),
    )

    transaction_id = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("transactions.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    opened_by = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    reason_code = db.Column(db.String(40), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(
        db.String(20),
        nullable=False,
        default=DisputeStatus.OPEN,
        server_default=DisputeStatus.OPEN,
    )
    resolution = db.Column(db.Text, nullable=True)
    opened_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        server_default=db.func.now(),
    )
    closed_at = db.Column(db.DateTime(timezone=True), nullable=True)

    transaction = db.relationship("Transaction", foreign_keys=[transaction_id])
    opened_by_user = db.relationship("User", foreign_keys=[opened_by])
