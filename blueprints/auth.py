from datetime import datetime, timezone
from urllib.parse import urlsplit

from flask import (
    Blueprint, flash, g, redirect, render_template, request, session, url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from database import db
from database.models import User
from services.security import limiter, csrf

bp = Blueprint("auth", __name__)

# Used to spend the same time hashing when the username does not exist
_DUMMY_HASH = generate_password_hash("dummy-password-for-timing")


def _safe_next(target):
    """Allow only local paths, to avoid open redirects."""
    if not target or not target.startswith("/") or target.startswith("//") or "\\" in target:
        return None
    parts = urlsplit(target)
    if parts.scheme or parts.netloc:
        return None
    return target


def _login_username():
    return request.form.get("username", "").strip().lower() or "-"


def _failed_login(response):
    # A failed login re-renders the form (200); a success redirects (302)
    return response.status_code == 200


@bp.route("/login", methods=["GET", "POST"])
@limiter.limit("30 per 15 minutes", methods=["POST"],deduct_when=_failed_login, scope="login-ip")
@limiter.limit("5 per 15 minutes", key_func=_login_username, methods=["POST"],deduct_when=_failed_login, scope="login-user")
def login():
    if g.get("user") is not None:
        return redirect("/")

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = User.query.filter_by(username=username).first()
        if user is not None and user.is_active:
            ok = user.check_password(password)
        else:
            check_password_hash(_DUMMY_HASH, password)
            ok = False

        if ok:
            session.clear()  # new session on login (prevents session fixation)
            session["user_id"] = user.id
            session.permanent = True
            user.last_login_at = datetime.now(timezone.utc)
            db.session.commit()
            target = _safe_next(request.form.get("next") or request.args.get("next"))
            return redirect(target or "/")

        flash("Invalid username or password.", "error")
        return redirect(url_for("auth.login"))

    return render_template("auth/login.html", next=request.args.get("next", ""))


@bp.route("/logout", methods=["POST"])
#@csrf.exempt
def logout():
    session.clear()
    return redirect(url_for("auth.login"))