from flask import Blueprint, redirect, url_for

bp = Blueprint("settings", __name__, url_prefix="/settings")

@bp.route("/")
def index():
    return redirect(url_for("settings.users_index"))

from . import users, roles, audit 