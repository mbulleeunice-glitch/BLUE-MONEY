from flask import Blueprint, jsonify, request, session

from app.routes.helpers import current_user, resolve_user, role_codes
from app.security.tokens import issue_token
from app.services.auth_service import AuthRepository, public_user
from app.utils.errors import ApiError


auth_blueprint = Blueprint("auth", __name__, url_prefix="/auth")


def repository() -> AuthRepository:
    from flask import current_app

    return current_app.extensions["auth_repository"]


def _session_payload(user, include_token: bool = True) -> dict:
    payload = {
        "authenticated": True,
        "user": public_user(user),
        "roles": role_codes(user),
    }
    if include_token:
        payload["token"] = issue_token(user)
        payload["token_type"] = "Bearer"
    return payload


def _start_session(user) -> None:
    session.clear()
    session["phone"] = user.phone_e164


@auth_blueprint.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    user = repository().register(
        data.get("full_name", ""),
        data.get("phone", ""),
        data.get("password", ""),
        data.get("email"),
    )
    _start_session(user)
    return jsonify(_session_payload(user)), 201


@auth_blueprint.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    user = repository().authenticate(
        data.get("phone", ""),
        data.get("password", ""),
    )
    _start_session(user)
    return jsonify(_session_payload(user)), 200


@auth_blueprint.post("/logout")
def logout():
    if resolve_user() is None:
        raise ApiError("UNAUTHENTICATED", "Aucune session active.", 401)

    session.clear()
    return jsonify({"authenticated": False}), 200


@auth_blueprint.get("/me")
def me():
    user = current_user()
    return jsonify(_session_payload(user, include_token=False)), 200
