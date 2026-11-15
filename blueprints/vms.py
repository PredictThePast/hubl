from flask import Blueprint, render_template, redirect, url_for, flash
from services import audit, kvm_client

bp = Blueprint("vms", __name__, url_prefix="/vms")

ACTIONS = {
    "start": "started",
    "shutdown": "asked to shut down",
    "reboot": "asked to reboot",
    "destroy": "forced off",
}

@bp.route("/")
def list_all():
    try:
        items = kvm_client.list_all()
    except Exception as e:
        flash(f"Error connecting to libvirt: {e}", "error")
        items = []
    return render_template("vms/list.html", vms=items)

@bp.route("/<name>/<action>", methods=["POST"])
def run_action(name, action):
    action = action.lower()
    if action not in ACTIONS:
        flash(f"Unknown action '{action}'.", "error")
        return redirect(url_for("vms.list_all"))

    error = None
    try:
        kvm_client.run_action(name, action)
    except Exception as e:
        error = f"Could not {action} '{name}': {e}"

    audit.record(f"vm.{action}", "vm", name, {"forced": action == "destroy"})
    if error:
        flash(error, "error")
    else:
        flash(f"VM '{name}' {ACTIONS[action]}.", "success")

    return redirect(url_for("vms.list_all"))