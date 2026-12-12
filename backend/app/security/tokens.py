import uuid

from flask import current_app
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.extensions import db
from app.models import User

TOKEN_SALT = "blue-money-auth-token"


def _serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt=TOKEN_SALT)


def issue_token(user: User) -> str:
    """Return a signed bearer token identifying the user."""
    return _serializer().dumps({"uid": str(user.id)})


def user_from_token(token: str | None) -> User | None:
    if not token:
        return None
    try:
        payload = _serializer().loads(
            token,
            max_age=current_app.config["AUTH_TOKEN_MAX_AGE"],
        )
    except (BadSignature, SignatureExpired):
        return None

    user_id = payload.get("uid") if isinstance(payload, dict) else None
    if not user_id:
        return None
    try:
        return db.session.get(User, uuid.UUID(str(user_id)))
    except (TypeError, ValueError):
        return None
