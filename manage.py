import click

from app import app
from config import Config
from database import db
from database.models import User


@click.group()
def cli():
    """Hubl maintenance commands."""


@cli.command("reset-password")
@click.argument("username", required=False)
@click.option("--password", help="New password (prompted if omitted).")
def reset_password(username, password):
    """Reset a user's password and re-activate the account."""
    with app.app_context():
        if not username:
            names = [u.username for u in User.query.order_by(User.username)]
            raise click.ClickException(
                "Usage: reset-password USERNAME. Existing users: "
                + (", ".join(names) or "none")
            )

        user = User.query.filter_by(username=username).first()
        if user is None:
            raise click.ClickException(f"User '{username}' not found.")

        if password is None:
            password = click.prompt(
                "New password", hide_input=True, confirmation_prompt=True
            )
        if not password:
            raise click.ClickException("Password cannot be empty.")
        if len(password) < Config.MIN_PASSWORD_LENGTH:
            raise click.ClickException(
                f"Password must be at least {Config.MIN_PASSWORD_LENGTH} characters."
            )

        user.set_password(password)
        user.is_active = True
        db.session.commit()
        click.echo(f"Password updated for '{username}'.")


if __name__ == "__main__":
    cli()