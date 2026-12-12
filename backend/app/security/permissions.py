from app.extensions import db
from app.models import AgentProfile, User
from app.models.constants import AccountStatus, AgentStatus, RoleCode
from app.utils.errors import ApiError


def require_active_user(user: User | None) -> User:
    if user is None or user.account_status != AccountStatus.ACTIVE:
        raise ApiError("ACCOUNT_INACTIVE", "Ce compte n'est pas actif.", 403)
    return user


def require_agent_or_admin(user: User | None) -> User:
    require_active_user(user)
    if user.has_role(RoleCode.ADMIN):
        return user
    if user.has_role(RoleCode.AGENT):
        profile = db.session.get(AgentProfile, user.id)
        if profile is not None and profile.status == AgentStatus.ACTIVE:
            return user
    raise ApiError(
        "FORBIDDEN",
        "Un agent actif ou un administrateur est requis pour cette operation.",
        403,
    )
