from sqlalchemy import CheckConstraint

from app.extensions import db
from app.models.constants import AgentStatus, in_check
from app.models.mixins import UUIDPrimaryKeyMixin


class AgentLocation(UUIDPrimaryKeyMixin, db.Model):
    __tablename__ = "agent_locations"

    code = db.Column(db.String(32), nullable=False, unique=True)
    name = db.Column(db.String(120), nullable=False)
    address = db.Column(db.String(255), nullable=True)
    city = db.Column(db.String(80), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True, server_default=db.true())

    agent_profiles = db.relationship("AgentProfile", back_populates="location")


class AgentProfile(db.Model):
    __tablename__ = "agent_profiles"
    __table_args__ = (
        CheckConstraint(in_check("status", AgentStatus.ALL), name="status_values"),
    )

    user_id = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    agent_code = db.Column(db.String(32), nullable=False, unique=True)
    location_id = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("agent_locations.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    status = db.Column(
        db.String(20),
        nullable=False,
        default=AgentStatus.ACTIVE,
        server_default=AgentStatus.ACTIVE,
    )
    activated_at = db.Column(db.DateTime(timezone=True), nullable=True)

    user = db.relationship("User", back_populates="agent_profile", foreign_keys=[user_id])
    location = db.relationship("AgentLocation", back_populates="agent_profiles")
