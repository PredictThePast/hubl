import os
import secrets
from pathlib import Path
from dotenv import load_dotenv
from datetime import timedelta

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("DATA_DIR", BASE_DIR / "data")).resolve()#db and SECRET_KEY dir
DATA_DIR.mkdir(parents=True, exist_ok=True)

def _bool(name, default="true"):
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes", "on")

def _load_secret_key():#creates secret key if not exists in .env
    env_key = os.environ.get("SECRET_KEY")
    if env_key:
        return env_key
    path = DATA_DIR / "secret_key"
    if not path.exists():
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w") as f:
                f.write(secrets.token_hex(32))
        except FileExistsError:
            pass
    return path.read_text().strip()

def _cookie_secure_mode():
    value = os.environ.get("COOKIE_SECURE", "auto").strip().lower()
    return value if value in ("auto", "true", "false") else "auto"

class Config:
    SECRET_KEY = _load_secret_key()

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{DATA_DIR / 'hubl.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SESSION_COOKIE_NAME = "hubl_session"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    # Only enable when served over HTTPS, otherwise the browser drops the cookie
    COOKIE_SECURE = _cookie_secure_mode()          # auto | true | false
    TRUSTED_PROXY_HOPS = max(0, int(os.environ.get("TRUSTED_PROXY_HOPS", 0)))

    PERMANENT_SESSION_LIFETIME = timedelta(hours=int(os.environ.get("SESSION_HOURS", 8)))

    MIN_PASSWORD_LENGTH = int(os.environ.get("MIN_PASSWORD_LENGTH", 10))

    WTF_CSRF_TIME_LIMIT = None

    DOCKER_HOST = os.environ.get("DOCKER_HOST", "unix:///var/run/docker.sock")
    LIBVIRT_URI = os.environ.get("LIBVIRT_URI", "").strip()
    BOOKMARKS_FILE = os.environ.get("BOOKMARKS_FILE", "data/bookmarks.json")

    TLS_ENABLED = _bool("TLS_ENABLED")
    TLS_CERT = Path(os.environ.get("TLS_CERT", DATA_DIR / "certs" / "hubl.crt"))
    TLS_KEY = Path(os.environ.get("TLS_KEY", DATA_DIR / "certs" / "hubl.key"))
    TLS_HOSTS = [h.strip() for h in os.environ.get("TLS_HOSTS", "localhost,127.0.0.1").split(",") if h.strip()]

    #REVIEW - PORT NR
    PORT = int(os.environ.get("PORT", 5000))
    DEBUG = _bool("FLASK_DEBUG", "false")

    ENABLE_CONTAINERS = _bool("ENABLE_CONTAINERS")
    ENABLE_VMS = _bool("ENABLE_VMS", "true") and bool(LIBVIRT_URI)

    ICON_BASE_URL = os.environ.get(
        "ICON_BASE_URL",
        "https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg",
    ).rstrip("/")