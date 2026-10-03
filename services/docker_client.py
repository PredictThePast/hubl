import re

import docker
from config import Config

ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def _client():
    return docker.DockerClient(base_url=Config.DOCKER_HOST)


def get_logs(name, lines=200):
    container = _client().containers.get(name)
    raw = container.logs(tail=lines).decode("utf-8", errors="replace")
    return ANSI.sub("", raw)


def list_all():
    return [
        {
            "id": c.short_id,
            "name": c.name,
            "status": c.status,
            "image": c.image.tags[0] if c.image.tags else c.image.short_id,
        }
        for c in _client().containers.list(all=True)
    ]


def run_action(name, action):
    container = _client().containers.get(name)
    {"start": container.start, "stop": container.stop, "restart": container.restart}[action]()