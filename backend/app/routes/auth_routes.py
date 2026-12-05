from flask import Blueprint, jsonify, request, session

from app.services.auth_service import AuthRepository
from app.utils.errors import ApiError


auth_blueprint = Blueprint("auth", __name__, url_prefix="/auth")


def repository() -> AuthRepository:
    from flask import current_app

    return current_app.extensions["auth_repository"]


@auth_blueprint.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    user = repository().register(
        data.get("full_name", ""),
        data.get("phone", ""),
        data.get("password", ""),
    )
    return jsonify({"user": user}), 201


@auth_blueprint.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    user = repository().authenticate(
        data.get("phone", ""),
        data.get("password", ""),
    )
    session.clear()
    session["phone"] = user["phone"]
    return jsonify({"authenticated": True, "user": user}), 200


@auth_blueprint.post("/logout")
def logout():
    if "phone" not in session:
        raise ApiError("UNAUTHENTICATED", "Aucune session active.", 401)

    session.clear()
    return jsonify({"authenticated": False}), 200


@auth_blueprint.get("/me")
def me():
    phone = session.get("phone")
    if phone is None:
        raise ApiError("UNAUTHENTICATED", "Authentification requise.", 401)

    user = repository().users.get(phone)
    if user is None:
        session.clear()
        raise ApiError("UNAUTHENTICATED", "Authentification requise.", 401)

    from app.services.auth_service import public_user

    return jsonify({"authenticated": True, "user": public_user(user)}), 200
