from flask import Blueprint, render_template, flash
from services import docker_client

bp = Blueprint("logs", __name__, url_prefix="/logs")

@bp.route("/")
def index():
    try:
        items = docker_client.list_all()
    except Exception as e:
        flash(f"Error connecting to Docker: {e}", "error")
        items = []
    return render_template("logs/index.html", containers=items)

@bp.route("/<name>")
def view(name):
    try:
        content = docker_client.get_logs(name)
    except Exception as e:
        flash(f"Error: {e}", "error")
        content = ""
    return render_template("logs/view.html", name=name, content=content)