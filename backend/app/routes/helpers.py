from flask import request, session

from app.extensions import db
from app.models import AgentProfile, User
from app.models.constants import AccountStatus, AgentStatus, RoleCode
from app.repositories.user_repository import UserRepository
from app.security.tokens import user_from_token
from app.utils.errors import ApiError


def _bearer_token() -> str | None:
    header = request.headers.get("Authorization", "")
    scheme, _, value = header.partition(" ")
    if scheme.lower() == "bearer" and value.strip():
        return value.strip()
    return None


def resolve_user() -> User | None:
    """Return the authenticated user from the session or a bearer token."""
    phone = session.get("phone")
    if phone is not None:
        user = UserRepository().get_by_phone(phone)
        if user is not None:
            return user
        session.clear()

    return user_from_token(_bearer_token())


def current_user() -> User:
    user = resolve_user()
    if user is None:
        raise ApiError("UNAUTHENTICATED", "Authentification requise.", 401)
    if user.account_status != AccountStatus.ACTIVE:
        raise ApiError("ACCOUNT_INACTIVE", "Ce compte n'est pas actif.", 403)
    return user


def role_codes(user: User) -> list[str]:
    codes = {
        assignment.role.code
        for assignment in user.role_assignments
        if assignment.role is not None
    }
    return [code for code in (RoleCode.CUSTOMER, RoleCode.AGENT, RoleCode.ADMIN) if code in codes]


def is_agent_or_admin(user: User) -> bool:
    codes = role_codes(user)
    if RoleCode.ADMIN in codes:
        return True
    if RoleCode.AGENT in codes:
        profile = db.session.get(AgentProfile, user.id)
        return profile is not None and profile.status == AgentStatus.ACTIVE
    return False
