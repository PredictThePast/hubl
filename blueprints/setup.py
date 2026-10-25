import time
from importlib.util import find_spec

from flask import (
    Blueprint, flash, redirect, render_template, request, session, url_for,
)
from sqlalchemy.exc import IntegrityError

from database import db
from database.models import Role, User
from services import docker_client, kvm_client, settings, setup_token
from config import Config

bp = Blueprint("setup", __name__, url_prefix="/setup")

STEPS = ["modules", "docker", "kvm", "finish"]
STEP_LABELS = {"modules": "Modules", "docker": "Docker", "kvm": "KVM"}
SESSION_TTL = 30 * 60  # seconds of inactivity before the wizard session expires


# ---------- Helpers ----------

def _authorized():
    """True if this browser unlocked the wizard recently. Refreshes the timer."""
    ts = session.get("setup_auth_at")
    if ts is None or time.time() - ts > SESSION_TTL:
        session.pop("setup_auth_at", None)
        return False
    session["setup_auth_at"] = int(time.time())
    return True


def _require_auth():
    if not _authorized():
        return redirect(url_for("setup.index"))
    return None


def _skipped(step):
    return (
        (step == "docker" and not settings.is_module_active("containers"))
        or (step == "kvm" and not settings.is_module_active("vms"))
    )


def _next_endpoint(current):
    for step in STEPS[STEPS.index(current) + 1:]:
        if not _skipped(step):
            return f"setup.{step}"
    return "setup.finish"


def _prev_endpoint(current):
    for step in reversed(STEPS[:STEPS.index(current)]):
        if not _skipped(step):
            return f"setup.{step}"
    return "setup.modules"


def _back(current):
    prev = _prev_endpoint(current)
    return url_for(prev), STEP_LABELS[prev.split(".", 1)[1]]


# ---------- Gate: setup token ----------

@bp.route("/", methods=["GET", "POST"])
def index():
    if _authorized():
        return redirect(url_for("setup.modules"))

    if setup_token.state() != "valid":
        return render_template("setup/unavailable.html", state=setup_token.state()), 403

    if request.method == "POST":
        ok, error = setup_token.verify(request.form.get("token", ""))
        if ok:
            session["setup_auth_at"] = int(time.time())
            return redirect(url_for("setup.modules"))
        flash(error, "error")
        if setup_token.state() != "valid":
            return render_template("setup/unavailable.html", state=setup_token.state()), 403

    return render_template("setup/token.html")


# ---------- Step 1: modules ----------

@bp.route("/modules", methods=["GET", "POST"])
def modules():
    blocked = _require_auth()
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


# ---------- Steps 2 and 3: connections ----------

def _connection_step(current, title, step_no, label, hint, key, tester):
    blocked = _require_auth()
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

    back_url, back_label = _back(current)
    return render_template(
        "setup/connection.html",
        title=title, step_no=step_no, label=label, hint=hint,
        value=value, result=result,
        back_url=back_url, back_label=back_label,
    )


@bp.route("/docker", methods=["GET", "POST"])
def docker():
    return _connection_step(
        "docker", "Docker", 2, "Docker host",
        "Example: unix:///var/run/docker.sock or tcp://192.168.1.10:2375",
        "docker.host", docker_client.test_connection,
    )


@bp.route("/kvm", methods=["GET", "POST"])
def kvm():
    return _connection_step(
        "kvm", "KVM / libvirt", 3, "libvirt URI",
        "Example: qemu:///system or qemu+ssh://user@host/system",
        "libvirt.uri", kvm_client.test_connection,
    )


# ---------- Step 4: summary + administrator account ----------

def _render_finish(username=""):
    back_url, back_label = _back("finish")
    summary = {
        "containers": settings.is_module_active("containers"),
        "vms": settings.is_module_active("vms"),
        "docker_host": settings.get("docker.host"),
        "libvirt_uri": settings.get("libvirt.uri"),
    }
    return render_template(
        "setup/finish.html",
        summary=summary, username=username,
        back_url=back_url, back_label=back_label,
    )


@bp.route("/finish", methods=["GET", "POST"])
def finish():
    blocked = _require_auth()
    if blocked:
        return blocked

    if request.method == "GET":
        return _render_finish()

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    confirm = request.form.get("confirm", "")

    error = None
    if not username:
        error = "Username is required."
    elif len(password) < Config.MIN_PASSWORD_LENGTH:
        error = f"Password must be at least {Config.MIN_PASSWORD_LENGTH} characters."

    admin_role = Role.query.filter_by(name="admin").first()
    if error is None and admin_role is None:
        error = "Admin role not found. Run 'flask seed'."

    if error:
        flash(error, "error")
        return _render_finish(username)

    # One transaction: create admin, mark setup complete, drop the token.
    # Setup is incomplete here, so any existing user is a leftover from an old run.
    for old in User.query.all():
        db.session.delete(old)
    db.session.flush()

    user = User(username=username)
    user.set_password(password)
    user.roles.append(admin_role)
    db.session.add(user)
    settings.set_value("setup_complete", True, commit=False)
    setup_token.clear(commit=False)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash("Could not create the account. Please try again.", "error")
        return _render_finish(username)

    session.clear()
    session["user_id"] = user.id  # Phase 4 login will read this
    return redirect("/")