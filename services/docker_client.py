import re

import docker
from services import settings

ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def _client(host=None):
    return docker.DockerClient(base_url=host or settings.get("docker.host"))


def test_connection(host=None):
    """Used by the setup wizard's 'Test connection' button. Returns (ok, message)."""
    try:
        client = _client(host)
        client.ping()
        version = client.version().get("Version", "?")
        count = len(client.containers.list(all=True))
        return True, f"Connected (Docker {version}, {count} containers)."
    except Exception as e:
        return False, f"Failed: {e}"


def get_logs(name, lines=200):
    container = _client().containers.get(name)
    raw = container.logs(tail=lines).decode("utf-8", errors="replace")
    return ANSI.sub("", raw)


def _image_name(c):
    ref = c.attrs.get("Config", {}).get("Image") or ""
    if ref.startswith("sha256:") or not ref:
        ref = (c.attrs.get("Image") or "").removeprefix("sha256:")[:12]
    return ref


def list_all():
    return [
        {
            "id": c.short_id,
            "name": c.name,
            "status": c.status,
            "image": _image_name(c),
        }
        for c in _client().containers.list(all=True)
    ]

def run_action(name, action):
    container = _client().containers.get(name)
    {"start": container.start, "stop": container.stop, "restart": container.restart}[action]()