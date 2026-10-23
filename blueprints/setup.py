import os
import secrets
from importlib.util import find_spec

from flask import (
    Blueprint, current_app, flash, redirect, render_template,
    request, session, url_for,
)

from config import DATA_DIR
from database import db
from database.models import Role, User
from services import settings

from sqlalchemy.exc import IntegrityError

from services import docker_client, kvm_client, settings

bp = Blueprint("setup", __name__, url_prefix="/setup")

TOKEN_FILE = DATA_DIR / "setup_token"
STEPS = ["modules", "docker", "kvm", "summary"]
_token_logged = False


# ---------- Helpers ----------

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


def _require_session():
    """Return a redirect if this browser is not the one running the wizard."""
    user_id = session.get("setup_user_id")
    if user_id is None or db.session.get(User, user_id) is None:
        return redirect(url_for("setup.index"))
    return None


def _next_endpoint(current):
    """Next step after `current`, skipping steps for disabled modules."""
    idx = STEPS.index(current)
    for step in STEPS[idx + 1:]:
        if step == "docker" and not settings.is_module_active("containers"):
            continue
        if step == "kvm" and not settings.is_module_active("vms"):
            continue
        return f"setup.{step}"
    return "setup.summary"

def _prev_endpoint(current):
    """Previous step before `current`, skipping steps for disabled modules."""
    idx = STEPS.index(current)
    for step in reversed(STEPS[:idx]):
        if step == "docker" and not settings.is_module_active("containers"):
            continue
        if step == "kvm" and not settings.is_module_active("vms"):
            continue
        return f"setup.{step}"
    return "setup.modules"

# ---------- Step 1: administrator account ----------

@bp.route("/", methods=["GET", "POST"])
def index():
    existing = User.query.first()
    if existing is not None:
        # Resume the wizard if this browser created the admin, otherwise block
        if session.get("setup_user_id") == existing.id:
            return redirect(url_for("setup.modules"))
        return render_template("setup/blocked.html"), 403

    # No users yet: drop any stale wizard session left over from a previous run
    session.pop("setup_user_id", None)

    _log_token_once()

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        token = request.form.get("token", "").strip()

        error = None
        if token_required() and not secrets.compare_digest(
            token.encode(), _get_token().encode()
        ):
            error = "Invalid setup token."
        elif not username:
            error = "Username is required."
        elif len(password) < 1:  # TESTING ONLY: restore to >= 10 before publishing
            error = "Password is required."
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
                try:
                    db.session.commit()
                except IntegrityError:
                    db.session.rollback()
                    flash("Could not create the account. Please try again.", "error")
                    return render_template("setup/admin.html", token_required=token_required())
                session["setup_user_id"] = user.id
                return redirect(url_for("setup.modules"))

    return render_template("setup/admin.html", token_required=token_required())


# ---------- Step 2: modules ----------

@bp.route("/modules", methods=["GET", "POST"])
def modules():
    blocked = _require_session()
    if blocked:
        return blocked

    if request.method == "POST":
        settings.set_many({
            "modules.containers": "containers" in request.form,
            "modules.vms": "vms" in request.form,
        })
        return redirect(url_for(_next_endpoint("modules")))

    return render_template(
        "setup/modules.html",
        containers=settings.is_module_active("containers"),
        vms=settings.is_module_active("vms"),
        libvirt_available=find_spec("libvirt") is not None,
    )


# ---------- Steps 3 and 4: connection settings ----------

def _connection_step(current, title, step_no, label, hint, key, tester):
    """Shared view for steps that configure a connection and offer a test button."""
    blocked = _require_session()
    if blocked:
        return blocked

    value = settings.get(key) or ""
    result = None

    if request.method == "POST":
        value = request.form.get("value", "").strip()
        action = request.form.get("action")

        if not value:
            result = (False, "This field is required.")
        elif action == "test":
            result = tester(value)  # returns (ok, message)
        else:
            settings.set_value(key, value)
            return redirect(url_for(_next_endpoint(current)))

    prev = _prev_endpoint(current)
    return render_template(
        "setup/connection.html",
        title=title, step_no=step_no, label=label, hint=hint,
        value=value, result=result,
        back_url=url_for(prev),
        back_label="Modules" if prev == "setup.modules" else "Docker",
    )


@bp.route("/docker", methods=["GET", "POST"])
def docker():
    return _connection_step(
        "docker", "Docker", 3, "Docker host",
        "Example: unix:///var/run/docker.sock or tcp://192.168.1.10:2375",
        "docker.host", docker_client.test_connection,
    )


@bp.route("/kvm", methods=["GET", "POST"])
def kvm():
    return _connection_step(
        "kvm", "KVM / libvirt", 4, "libvirt URI",
        "Example: qemu:///system or qemu+ssh://user@host/system",
        "libvirt.uri", kvm_client.test_connection,
    )


# ---------- Placeholders for the next steps ----------


@bp.route("/summary")
def summary():
    blocked = _require_session()
    return blocked or "Step 5 (summary) coming next."