import os
from dotenv import load_dotenv

load_dotenv()

def _bool(name, default="true"):
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes", "on")

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")
    if not SECRET_KEY:
        raise RuntimeError("Set SECRET_KEY in the .env file")

    DOCKER_HOST = os.environ.get("DOCKER_HOST", "unix:///var/run/docker.sock")
    LIBVIRT_URI = os.environ.get("LIBVIRT_URI", "").strip()
    BOOKMARKS_FILE = os.environ.get("BOOKMARKS_FILE", "data/bookmarks.json")
    PORT = int(os.environ.get("PORT", 5000))
    DEBUG = _bool("FLASK_DEBUG", "false")

    ENABLE_CONTAINERS = _bool("ENABLE_CONTAINERS")
    ENABLE_LOGS = _bool("ENABLE_LOGS")
    ENABLE_VMS = _bool("ENABLE_VMS", "true") and bool(LIBVIRT_URI)

    ICON_BASE_URL = os.environ.get(
        "ICON_BASE_URL",
        "https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/svg",
    ).rstrip("/")