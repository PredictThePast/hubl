import re

from . import bp

from flask import Blueprint, flash, redirect, render_template, request, url_for

from database import db
from database.models import Permission, Role, User


NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,31}$")


def _user_count(role):
    return User.query.filter(User.roles.any(Role.id == role.id)).count()


@bp.route("/roles")
def roles_index():
    roles = Role.query.order_by(Role.name).all()
    counts = {r.id: _user_count(r) for r in roles}
    return render_template("settings/roles/index.html", roles=roles, counts=counts)


@bp.route("/roles/create", methods=["POST"])
def roles_create():
    name = request.form.get("name", "").strip().lower()
    description = request.form.get("description", "").strip()[:200]

    if not NAME_RE.match(name):
        flash("Role name must be 2-32 characters: lowercase letters, digits, '-' or '_'.", "error")
    elif Role.query.filter_by(name=name).first() is not None:
        flash(f"Role '{name}' already exists.", "error")
    else:
        role = Role(name=name, description=description, is_system=False)
        db.session.add(role)
        db.session.commit()
        flash(f"Role '{name}' created. Choose its permissions below.", "success")
        return redirect(url_for("settings.roles_edit", role_id=role.id))
    return redirect(url_for("settings.roles_index"))


@bp.route("/roles/<int:role_id>", methods=["GET", "POST"])
def roles_edit(role_id):
    role = db.get_or_404(Role, role_id)
    locked = role.name == "admin"

    if request.method == "POST":
        if locked:
            flash("The admin role cannot be changed.", "error")
            return redirect(url_for("settings.roles_index"))

        ids = request.form.getlist("permissions", type=int)
        role.permissions = (
            Permission.query.filter(Permission.id.in_(ids)).all() if ids else []
        )
        role.description = request.form.get("description", "").strip()[:200]
        db.session.commit()
        flash(f"Role '{role.name}' updated.", "success")
        return redirect(url_for("settings.roles_index"))

    permissions = Permission.query.order_by(Permission.code).all()
    return render_template(
        "settings/roles/edit.html", role=role, permissions=permissions,
        selected_ids={p.id for p in role.permissions}, locked=locked,
    )


@bp.route("/roles/<int:role_id>/delete", methods=["POST"])
def roles_delete(role_id):
    role = db.get_or_404(Role, role_id)

    if role.is_system or role.name == "admin":
        flash("Built-in roles cannot be deleted.", "error")
    elif _user_count(role) > 0:
        flash(f"Role '{role.name}' is still assigned to users.", "error")
    else:
        db.session.delete(role)
        db.session.commit()
        flash(f"Role '{role.name}' deleted.", "success")
    return redirect(url_for("settings.roles_index"))