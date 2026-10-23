import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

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

class Config:
    SECRET_KEY = _load_secret_key()

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{DATA_DIR / 'hubl.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False


    DOCKER_HOST = os.environ.get("DOCKER_HOST", "unix:///var/run/docker.sock")
    LIBVIRT_URI = os.environ.get("LIBVIRT_URI", "").strip()
    BOOKMARKS_FILE = os.environ.get("BOOKMARKS_FILE", "data/bookmarks.json")

    #REVIEW - PORT NR
    PORT = int(os.environ.get("PORT", 5000))
    DEBUG = _bool("FLASK_DEBUG", "false")

    ENABLE_CONTAINERS = _bool("ENABLE_CONTAINERS")
    ENABLE_VMS = _bool("ENABLE_VMS", "true") and bool(LIBVIRT_URI)

    ICON_BASE_URL = os.environ.get(
        "ICON_BASE_URL",
        "https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg",
    ).rstrip("/")