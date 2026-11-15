from docker.errors import APIError, NotFound
from services import settings
from flask import Blueprint, flash, redirect, render_template, url_for

from services import audit, docker_client

bp = Blueprint("containers", __name__, url_prefix="/containers")

SELF_NAME = "hubl"
PAST_TENSE = {"start": "started", "stop": "stopped", "restart": "restarted"}


class LibvirtUnavailable(Exception):
    """Raised when libvirt is missing or not configured."""

def _conn():
    # Lazy import: libvirt-python is optional
    try:
        import libvirt
    except ImportError as e:
        raise LibvirtUnavailable("libvirt-python is not installed.") from e
    uri = (settings.get("libvirt.uri") or "").strip()
    if not uri:
        raise LibvirtUnavailable("The libvirt URI is not configured.")
    return libvirt.open(uri)


def test_connection(uri=None):
    """Used by the setup wizard's 'Test connection' button. Returns (ok, message)."""
    try:
        import libvirt
    except ImportError:
        return False, "libvirt-python is not installed."
    uri = (uri or settings.get("libvirt.uri") or "").strip()
    if not uri:
        return False, "Enter a URI (e.g. qemu:///system)."
    try:
        conn = libvirt.open(uri)
    except Exception as e:
        return False, f"Failed: {e}"
    try:
        return True, f"Connected ({conn.getType()}, {len(conn.listAllDomains())} VMs)."
    finally:
        conn.close()

@bp.route("/")
def list_all():
    try:
        items = docker_client.list_all()
    except Exception as e:
        flash(f"Could not connect to Docker: {e}", "error")
        items = []
    return render_template("containers/list.html", containers=items, self_name=SELF_NAME)


@bp.route("/<name>/<action>", methods=["POST"])
def run_action(name, action):
    action = action.lower()
    if action not in PAST_TENSE:
        flash(f"Unknown action '{action}'.", "error")
        return redirect(url_for("containers.list_all"))

    if name == SELF_NAME and action in ("stop", "restart"):
        audit.record(f"container.{action}", "container", name, False, "Blocked: Hubl cannot control itself.")
        flash("Hubl cannot stop or restart itself from its own interface.", "error")
        return redirect(url_for("containers.list_all"))

    error = None
    try:
        docker_client.run_action(name, action)
    except NotFound:
        error = f"Container '{name}' was not found."
    except APIError as e:
        error = f"Docker could not {action} '{name}': {e.explanation or e}"
    except Exception as e:
        error = f"Could not {action} '{name}': {e}"

    audit.record(f"container.{action}", "container", name)
    if error:
        flash(error, "error")
    else:
        flash(f"Container '{name}' {PAST_TENSE[action]} successfully.", "success")

    return redirect(url_for("containers.list_all"))

@bp.route("/<name>/logs")
def logs(name):
    try:
        content = docker_client.get_logs(name)
    except NotFound:
        flash(f"Container '{name}' was not found.", "error")
        return redirect(url_for("containers.list_all"))
    except APIError as e:
        flash(f"Docker could not read logs for '{name}': {e.explanation or e}", "error")
        return redirect(url_for("containers.list_all"))
    except Exception as e:
        flash(f"Could not read logs for '{name}': {e}", "error")
        return redirect(url_for("containers.list_all"))
    return render_template("containers/logs.html", name=name, content=content)