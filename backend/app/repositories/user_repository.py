from sqlalchemy import select

from app.extensions import db
from app.models import Role, User, UserRole
from app.models.constants import AccountStatus
from app.services.reference_data import ensure_role


class UserRepository:
    def get_by_id(self, user_id) -> User | None:
        return db.session.get(User, user_id)

    def get_by_phone(self, phone_e164: str) -> User | None:
        return db.session.scalar(select(User).where(User.phone_e164 == phone_e164))

    def get_by_public_id(self, public_id: str) -> User | None:
        return db.session.scalar(select(User).where(User.public_id == public_id))

    def get_by_email(self, email: str) -> User | None:
        return db.session.scalar(select(User).where(User.email == email))

    def create(
        self,
        full_name: str,
        phone_e164: str,
        password_hash: str,
        email: str | None = None,
        account_status: str = AccountStatus.ACTIVE,
    ) -> User:
        user = User(
            full_name=full_name,
            phone_e164=phone_e164,
            password_hash=password_hash,
            email=email,
            account_status=account_status,
        )
        db.session.add(user)
        db.session.flush()
        return user

    def assign_role(self, user: User, code: str, assigned_by: User | None = None) -> UserRole:
        existing = db.session.scalar(
            select(UserRole)
            .join(Role, Role.id == UserRole.role_id)
            .where(UserRole.user_id == user.id, Role.code == code)
        )
        if existing is not None:
            return existing

        role = ensure_role(code)
        assignment = UserRole(
            user=user,
            role=role,
            assigned_by=assigned_by.id if assigned_by is not None else None,
        )
        db.session.add(assignment)
        db.session.flush()
        return assignment

    def role_codes(self, user: User) -> list[str]:
        statement = (
            select(Role.code)
            .join(UserRole, UserRole.role_id == Role.id)
            .where(UserRole.user_id == user.id)
            .order_by(Role.code)
        )
        return list(db.session.scalars(statement).all())
