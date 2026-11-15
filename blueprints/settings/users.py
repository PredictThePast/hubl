from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError

from config import Config
from database import db
from database.models import Role, User

from . import bp

bp = Blueprint("users", __name__, url_prefix="/users")


def _is_active_admin(user):
    return user.is_active and any(r.name == "admin" for r in user.roles)


def _other_active_admins(exclude_id):
    q = (
        User.query.filter(User.is_active.is_(True), User.id != exclude_id)
        .join(User.roles)
        .filter(Role.name == "admin")
    )
    return q.distinct().count()


def _password_error(password):
    if len(password) < Config.MIN_PASSWORD_LENGTH:
        return f"Password must be at least {Config.MIN_PASSWORD_LENGTH} characters."
    return None


def _selected_roles():
    ids = request.form.getlist("roles", type=int)
    return Role.query.filter(Role.id.in_(ids)).all() if ids else []


def _all_roles():
    return Role.query.order_by(Role.name).all()


@bp.route("/")
def users_index():
    users = User.query.order_by(User.username).all()
    return render_template("settings/users/index.html", users=users, roles=_all_roles())


@bp.route("/create", methods=["POST"])
def users_create():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    selected = _selected_roles()

    error = None
    if not username or len(username) > 64:
        error = "Username is required (max 64 characters)."
    elif User.query.filter_by(username=username).first() is not None:
        error = f"User '{username}' already exists."
    else:
        error = _password_error(password)

    if error:
        flash(error, "error")
        return redirect(url_for("settings.users_index"))

    user = User(username=username)
    user.set_password(password)
    user.roles = selected
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash("Could not create the user.", "error")
    else:
        flash(f"User '{username}' created.", "success")
    return redirect(url_for("settings.users_index"))


@bp.route("/<int:user_id>", methods=["GET", "POST"])
def users_edit(user_id):
    user = db.get_or_404(User, user_id)
    is_self = user.id == g.user.id

    if request.method == "POST":
        selected = _selected_roles()
        is_active = "is_active" in request.form
        new_password = request.form.get("password", "")

        error = None
        if is_self and not is_active:
            error = "You cannot disable your own account."
        elif new_password:
            error = _password_error(new_password)

        if error is None:
            will_be_admin = is_active and any(r.name == "admin" for r in selected)
            if _is_active_admin(user) and not will_be_admin and _other_active_admins(user.id) == 0:
                error = "At least one active administrator is required."

        if error:
            flash(error, "error")
            return render_template(
                "settings/users/edit.html", user=user, roles=_all_roles(), is_self=is_self,
                selected_ids={r.id for r in selected}, is_active=is_active,
            )

        user.roles = selected
        user.is_active = is_active
        if new_password:
            user.set_password(new_password)
        db.session.commit()
        flash(f"User '{user.username}' updated.", "success")
        return redirect(url_for("settings.users_index"))

    return render_template(
        "settings/users/edit.html", user=user, roles=_all_roles(), is_self=is_self,
        selected_ids={r.id for r in user.roles}, is_active=user.is_active,
    )


@bp.route("/<int:user_id>/delete", methods=["POST"])
def users_delete(user_id):
    user = db.get_or_404(User, user_id)

    if user.id == g.user.id:
        flash("You cannot delete your own account.", "error")
    elif _is_active_admin(user) and _other_active_admins(user.id) == 0:
        flash("At least one active administrator is required.", "error")
    else:
        db.session.delete(user)
        db.session.commit()
        flash(f"User '{user.username}' deleted.", "success")
    return redirect(url_for("settings.users_index"))