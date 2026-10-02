from flask import Blueprint, render_template, redirect, url_for, flash
from services import docker_client

bp = Blueprint("containers", __name__, url_prefix="/containers")

@bp.route("/")
def list_all():
    try:
        items = docker_client.list_all()
    except Exception as e:
        flash(f"Error connecting to Docker: {e}", "error")
        items = []
    return render_template("containers/list.html", containers=items)

@bp.route("/<name>/<action>", methods=["POST"])
def run_action(name, action):
    if action not in ("start", "stop", "restart"):
        flash("Invalid action", "error")
        return redirect(url_for("containers.list_all"))
    try:
        docker_client.run_action(name, action)
        flash(f"{action} on {name}: OK", "ok")
    except Exception as e:
        flash(f"Error: {e}", "error")
    return redirect(url_for("containers.list_all"))