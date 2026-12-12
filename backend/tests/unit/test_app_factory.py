from flask import Flask

from app import create_app


def test_create_app_returns_flask_application():
    app = create_app()

    assert isinstance(app, Flask)


def test_create_app_applies_test_configuration():
    app = create_app({"TESTING": True})

    assert app.config["TESTING"] is True
