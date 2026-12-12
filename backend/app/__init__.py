import os

from flask import Flask

from app.config import Config
from app.cors import init_cors
from app.extensions import db, migrate
from app.routes.auth_routes import auth_blueprint
from app.routes.health_routes import health_blueprint
from app.routes.ui_routes import ui_blueprint
from app.routes.wallet_routes import wallet_blueprint
from app.services.auth_service import AuthRepository
from app.utils.errors import ApiError
from app.utils.responses import error_response


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config is not None:
        app.config.update(test_config)

    if app.config["SQLALCHEMY_DATABASE_URI"].startswith("sqlite:///"):
        os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)

    # Importing the models registers every table on db.metadata.
    from app import models  # noqa: F401

    from app.cli import register_commands

    register_commands(app)

    app.register_blueprint(health_blueprint)
    app.register_blueprint(auth_blueprint)
    app.register_blueprint(wallet_blueprint)
    app.register_blueprint(ui_blueprint)
    init_cors(app)
    app.extensions["auth_repository"] = AuthRepository()

    @app.errorhandler(ApiError)
    def application_error(error: ApiError):
        return error_response(error.code, error.message, error.status)

    @app.errorhandler(404)
    def not_found(_error):
        return error_response(
            "NOT_FOUND",
            "Ressource introuvable.",
            404,
        )

    @app.errorhandler(405)
    def method_not_allowed(_error):
        return error_response(
            "METHOD_NOT_ALLOWED",
            "Methode HTTP non autorisee.",
            405,
        )

    return app
