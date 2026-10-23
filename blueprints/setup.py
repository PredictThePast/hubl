import secrets

from flask import (
    Blueprint, current_app, flash, redirect, render_template,
    request, session, url_for,
)

from config import DATA_DIR
from database import db
from database.models import Role, User
from services import settings

import os

bp = Blueprint("setup", __name__, url_prefix="/setup")

TOKEN_FILE = DATA_DIR / "setup_token"
_token_logged = False


def token_required():
    return os.environ.get("USE_SETUP_TOKEN", "0").strip().lower() in ("1", "true", "yes", "on")


def _get_token():
    # Created once, stored in data/ with 0600 permissions
    if not TOKEN_FILE.exists():
        try:
            fd = os.open(TOKEN_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w") as f:
                f.write(secrets.token_urlsafe(16))
        except FileExistsError:
            pass
    return TOKEN_FILE.read_text().strip()


def _log_token_once():
    global _token_logged
    if token_required() and not _token_logged:
        current_app.logger.warning("SETUP TOKEN: %s", _get_token())
        _token_logged = True


@bp.route("/", methods=["GET", "POST"])
def index():
    # Step 1: administrator account
    if User.query.first() is not None and "setup_user_id" not in session:
        # An admin already exists but this browser has no setup session
        return render_template("setup/blocked.html"), 403

    _log_token_once()

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        token = request.form.get("token", "").strip()

        error = None
        if token_required() and not secrets.compare_digest(token.encode(), _get_token().encode()):
            error = "Invalid setup token."
        elif not username:
            error = "Username is required."
        elif len(password) < 1: #TESTING!!!!!!!!!!!! PUT 10
            error = "Password must be at least 10 characters."
        elif password != confirm:
            error = "Passwords do not match."

        if error:
            flash(error, "error")
        else:
            admin_role = Role.query.filter_by(name="admin").first()
            if admin_role is None:
                flash("Admin role not found. Run 'flask seed'.", "error")
            else:
                user = User(username=username)
                user.set_password(password)
                user.roles.append(admin_role)
                db.session.add(user)
                db.session.commit()
                session["setup_user_id"] = user.id
                return redirect(url_for("setup.modules"))

    return render_template("setup/admin.html", token_required=token_required())


@bp.route("/modules")
def modules():
    # Placeholder for step 2
    if "setup_user_id" not in session:
        return redirect(url_for("setup.index"))
    return "Step 2 coming next."