from flask import Blueprint, render_template, redirect, url_for, flash
from services import kvm_client

bp = Blueprint("vms", __name__, url_prefix="/vms")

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
    if action not in ("start", "shutdown", "reboot", "destroy"):
        flash("Invalid action", "error")
        return redirect(url_for("vms.list_all"))
    try:
        kvm_client.run_action(name, action)
        flash(f"{action} on {name}: OK", "ok")
    except Exception as e:
        flash(f"Error: {e}", "error")
    return redirect(url_for("vms.list_all"))