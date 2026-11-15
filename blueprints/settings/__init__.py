from flask import Blueprint, redirect, url_for, g

bp = Blueprint("settings", __name__, url_prefix="/settings")

@bp.route("/")
def index():
    if g.user.can("users.manage"):
        return redirect(url_for("settings.users_index"))
    return redirect(url_for("settings.audit_index"))

from . import users, roles, audit 