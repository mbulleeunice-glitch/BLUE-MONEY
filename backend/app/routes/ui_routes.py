from flask import Blueprint, redirect, render_template, url_for

from app.routes.helpers import resolve_user


ui_blueprint = Blueprint("ui", __name__)


@ui_blueprint.get("/")
def index():
    return redirect(url_for("ui.app_page"))


@ui_blueprint.get("/login")
def login_page():
    if resolve_user() is not None:
        return redirect(url_for("ui.app_page"))
    return render_template("login.html")


@ui_blueprint.get("/app")
def app_page():
    user = resolve_user()
    if user is None:
        return redirect(url_for("ui.login_page"))
    return render_template("app.html", user=user)
