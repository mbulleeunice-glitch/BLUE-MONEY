from sqlalchemy import CheckConstraint, select

from app.extensions import db
from app.models.constants import AccountStatus, WalletStatus, in_check
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin, new_user_public_id, utcnow


class User(UUIDPrimaryKeyMixin, TimestampMixin, db.Model):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("length(trim(full_name)) >= 2", name="full_name_min_length"),
        CheckConstraint("length(phone_e164) >= 8", name="phone_min_length"),
        CheckConstraint("phone_e164 LIKE '+%'", name="phone_starts_with_plus"),
        CheckConstraint(in_check("account_status", AccountStatus.ALL), name="account_status_values"),
    )

    public_id = db.Column(
        db.String(32),
        nullable=False,
        unique=True,
        default=new_user_public_id,
    )
    full_name = db.Column(db.String(120), nullable=False)
    phone_e164 = db.Column(db.String(20), nullable=False, unique=True, index=True)
    email = db.Column(db.String(255), nullable=True, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    pin_hash = db.Column(db.String(255), nullable=True)
    account_status = db.Column(
        db.String(20),
        nullable=False,
        default=AccountStatus.ACTIVE,
        server_default=AccountStatus.ACTIVE,
    )

    wallets = db.relationship(
        "Wallet",
        back_populates="owner",
        cascade="all, delete-orphan",
        order_by="Wallet.created_at",
    )
    role_assignments = db.relationship(
        "UserRole",
        back_populates="user",
        cascade="all, delete-orphan",
        foreign_keys="UserRole.user_id",
    )
    assigned_role_assignments = db.relationship(
        "UserRole",
        back_populates="assigned_by_user",
        foreign_keys="UserRole.assigned_by",
    )
    agent_profile = db.relationship(
        "AgentProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        foreign_keys="AgentProfile.user_id",
    )

    def has_role(self, code: str) -> bool:
        return any(
            assignment.role is not None and assignment.role.code == code
            for assignment in self.role_assignments
        )

    @property
    def wallet(self):
        active_wallets = [
            wallet for wallet in self.wallets if wallet.wallet_status != WalletStatus.CLOSED
        ]
        return active_wallets[0] if active_wallets else None

    def __repr__(self) -> str:
        return f"<User {self.phone_e164}>"


class Role(db.Model):
    __tablename__ = "roles"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    code = db.Column(db.String(32), nullable=False, unique=True)
    label = db.Column(db.String(80), nullable=False)

    user_assignments = db.relationship("UserRole", back_populates="role")

    def __repr__(self) -> str:
        return f"<Role {self.code}>"


class UserRole(db.Model):
    __tablename__ = "user_roles"

    user_id = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    role_id = db.Column(
        db.Integer,
        db.ForeignKey("roles.id", ondelete="CASCADE"),
        primary_key=True,
    )
    assigned_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, server_default=db.func.now())
    assigned_by = db.Column(
        db.Uuid(as_uuid=True),
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    user = db.relationship("User", back_populates="role_assignments", foreign_keys=[user_id])
    assigned_by_user = db.relationship(
        "User",
        back_populates="assigned_role_assignments",
        foreign_keys=[assigned_by],
    )
    role = db.relationship("Role", back_populates="user_assignments")


def user_has_role(user_id, code: str) -> bool:
    if user_id is None:
        return False
    statement = (
        select(Role.id)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(UserRole.user_id == user_id, Role.code == code)
    )
    return db.session.scalar(statement) is not None
