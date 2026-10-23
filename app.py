import os

import click
from flask import Flask, abort, redirect, request, url_for

from blueprints import containers, home, setup, vms
from config import Config
from database import db, migrate
import database.models  # noqa: F401
from services import settings

MODULE_BLUEPRINTS = {"containers", "vms"}


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    migrate.init_app(app, db)

    # Always register every blueprint; disabled modules return 404 below
    app.register_blueprint(setup.bp)#temp route only for setup
    app.register_blueprint(home.bp)
    app.register_blueprint(containers.bp)
    app.register_blueprint(vms.bp)

    # Must be registered BEFORE module_guard (runs in registration order)
    @app.before_request
    def setup_guard():
        if request.endpoint == "static":
            return None
        in_setup = request.blueprint == "setup"
        done = settings.setup_complete()
        if not done and not in_setup:
            return redirect(url_for("setup.index"))
        if done and in_setup:
            abort(404)
        return None

    @app.before_request
    def module_guard():
        bp = request.blueprint
        if bp in MODULE_BLUEPRINTS and not settings.is_module_active(bp):
            abort(404)

    @app.context_processor
    def inject_modules():
        return {"active_modules": settings.active_modules()}

    # Cache-busting for static files (review vs nginx cached assets)
    @app.url_defaults
    def add_static_version(endpoint, values):
        if endpoint == "static" and "filename" in values:
            path = os.path.join(app.static_folder, values["filename"])
            try:
                values["v"] = int(os.path.getmtime(path))
            except OSError:
                pass

    @app.cli.command("seed")
    def seed_command():
        """Create or update the permission catalog and default roles."""
        from database.seed import seed
        seed()
        click.echo("Permissions and default roles are up to date.")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=Config.PORT, debug=Config.DEBUG)