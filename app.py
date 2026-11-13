import os

import click
from flask import Flask, abort, g, redirect, request, session, url_for

from blueprints import auth, containers, home, roles, setup, users, vms
from config import Config
from database import db, migrate
import database.models  # noqa: F401
from database.models import User
from services import settings, setup_token

from flask import flash, render_template
from flask_wtf.csrf import CSRFError
from services.security import csrf, limiter

from urllib.parse import urlsplit
from werkzeug.middleware.proxy_fix import ProxyFix
from services.session import HublSessionInterface

from services.permissions import ALWAYS_ALLOWED, required_permission

MODULE_BLUEPRINTS = {"containers", "vms"}
PUBLIC_ENDPOINTS = {"static", "auth.login", "favicon"}


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    hops = app.config["TRUSTED_PROXY_HOPS"]
    if hops > 0:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=hops, x_proto=hops)
    app.session_interface = HublSessionInterface()

    db.init_app(app)
    migrate.init_app(app, db)

    csrf.init_app(app)
    limiter.init_app(app)

    app.register_blueprint(users.bp)
    app.register_blueprint(roles.bp)
    app.register_blueprint(setup.bp)
    app.register_blueprint(auth.bp)
    app.register_blueprint(home.bp)
    app.register_blueprint(containers.bp)
    app.register_blueprint(vms.bp)

    @app.route("/favicon.ico")
    def favicon():
        return redirect(url_for("static", filename="favicon.ico"), code=301)

    # Guards run in registration order: setup -> auth -> module
    @app.before_request
    def setup_guard():
        if request.endpoint in ("static", "favicon"):
            return None
        in_setup = request.blueprint == "setup"
        done = settings.setup_complete()
        if not done and not in_setup:
            return redirect(url_for("setup.index"))
        if done and in_setup:
            abort(404)
        return None

    @app.before_request
    def auth_guard():
        g.user = None
        if request.blueprint == "setup" or request.endpoint in ("static", "favicon"):
            return None

        user_id = session.get("user_id")
        user = db.session.get(User, user_id) if user_id else None
        if user is not None and user.is_active:
            g.user = user

        if g.user is None and request.endpoint not in PUBLIC_ENDPOINTS:
            if request.method == "GET" and "text/html" not in request.headers.get("Accept", ""):
                abort(401)
            if "user_id" in session:
                session.pop("user_id", None)
            target = request.full_path.rstrip("?") if request.method == "GET" else None
            return redirect(url_for("auth.login", next=target))
        return None

    @app.before_request
    def module_guard():
        bp = request.blueprint
        if bp in MODULE_BLUEPRINTS and not settings.is_module_active(bp):
            abort(404)

    @app.before_request
    def permission_guard():
        endpoint = request.endpoint
        if g.get("user") is None or endpoint is None:
            return None  # not logged in (handled by auth_guard) or unknown URL (404)
        if endpoint in ALWAYS_ALLOWED or request.blueprint == "setup":
            return None

        known, code = required_permission(endpoint, request.view_args)
        if not known or (code is not None and not g.user.can(code)):
            abort(403)
        return None

    @app.context_processor
    def inject_globals():
        user = g.get("user")
        return {
            "active_modules": settings.active_modules(),
            "current_user": user,
            "can": lambda code: bool(user and user.can(code)),
            "insecure_http": (
                not request.is_secure
                and (urlsplit("//" + request.host).hostname or "") not in ("localhost", "127.0.0.1", "::1")
            ),
        }

    @app.errorhandler(CSRFError)
    def csrf_error(e):
        app.logger.warning(
            "CSRF failure: %s | %s %s | ip=%s | origin=%s | referer=%s | session_token=%s | ua=%s",
            e.description,
            request.method,
            request.path,
            request.remote_addr,
            request.headers.get("Origin"),
            request.referrer,
            "csrf_token" in session,
            request.user_agent.string,
        )
        if request.endpoint == "auth.login":
            flash("Your session expired. Please sign in again.", "error")
            
            return redirect(url_for("auth.login", next=auth._safe_next(request.form.get("next"))))
        flash("The form expired or was invalid. Please try again.", "error")
        return redirect("/")
       
    @app.errorhandler(429)
    def too_many_requests(e):
        if request.endpoint == "auth.login":
            flash("Too many failed attempts. Try again in a few minutes.", "error")
            return render_template(
                "auth/login.html", next=request.form.get("next", "")
            ), 429
        return "Too many requests.", 429

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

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

    @app.cli.command("setup-token")
    def setup_token_command():
        """Generate a new one-time setup token (only while setup is incomplete)."""
        if settings.setup_complete():
            click.echo("Setup is already complete. No token needed.")
            return
        token = setup_token.issue()
        minutes = int(setup_token.TOKEN_TTL.total_seconds() // 60)
        click.echo("=" * 60)
        click.echo(f"HUBL SETUP TOKEN: {token}")
        click.echo(f"Valid for {minutes} minutes. Open /setup/ and paste it.")
        click.echo("=" * 60)

    return app


app = create_app()

# if __name__ == "__main__":
#     app.run(host="0.0.0.0", port=Config.PORT, debug=Config.DEBUG)