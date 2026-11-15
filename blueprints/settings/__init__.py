from flask import Blueprint, abort, g, redirect, url_for

bp = Blueprint("settings", __name__, url_prefix="/settings")


@bp.route("/")
def index():
    if g.user.can("users.manage"):
        return redirect(url_for("settings.users_index"))
    if g.user.can("audit.view"):
        return redirect(url_for("settings.audit_index"))
    abort(403)


from . import users, roles, audit  # noqa: E402,F401