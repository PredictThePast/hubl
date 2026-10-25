import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from services import settings

TOKEN_TTL = timedelta(minutes=15)
MAX_ATTEMPTS = 5

KEYS = ("setup.token_hash", "setup.token_expires", "setup.token_attempts")


def _hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def _now():
    return datetime.now(timezone.utc)


def issue():
    """Generate a new one-time token. Only its hash is stored."""
    token = secrets.token_urlsafe(24)
    settings.set_many({
        "setup.token_hash": _hash(token),
        "setup.token_expires": (_now() + TOKEN_TTL).isoformat(),
        "setup.token_attempts": 0,
    })
    return token


def clear(commit=True):
    settings.delete(*KEYS, commit=commit)


def state():
    """Return 'valid', 'missing', 'expired' or 'locked'."""
    if not settings.get("setup.token_hash"):
        return "missing"
    expires = settings.get("setup.token_expires")
    if not expires or _now() > datetime.fromisoformat(expires):
        return "expired"
    if settings.get("setup.token_attempts", 0) >= MAX_ATTEMPTS:
        return "locked"
    return "valid"


def verify(candidate):
    """Return (ok, error_message). Counts failed attempts."""
    if state() != "valid":
        return False, "The setup token is no longer valid."
    if hmac.compare_digest(_hash(candidate.strip()), settings.get("setup.token_hash")):
        return True, None
    attempts = settings.get("setup.token_attempts", 0) + 1
    settings.set_value("setup.token_attempts", attempts)
    left = MAX_ATTEMPTS - attempts
    return False, f"Invalid token. {left} attempt(s) left." if left > 0 else "Too many attempts."