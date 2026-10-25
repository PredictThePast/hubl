import json

from config import Config
from database import db
from database.models import Setting

MODULES = ("containers", "vms")

# Fallbacks used until a value is saved in the database.
# On first run they come from the environment (.env) via Config.
DEFAULTS = {
    "setup_complete": False,
    "modules.containers": Config.ENABLE_CONTAINERS,
    "modules.vms": Config.ENABLE_VMS,
    "docker.host": Config.DOCKER_HOST,
    "libvirt.uri": Config.LIBVIRT_URI,
}


def get(key, default=None):
    row = db.session.get(Setting, key)
    if row is None:
        return DEFAULTS.get(key, default)
    return json.loads(row.value)


def set_value(key, value, commit=True):
    payload = json.dumps(value)
    row = db.session.get(Setting, key)
    if row is None:
        db.session.add(Setting(key=key, value=payload))
    else:
        row.value = payload
    if commit:
        db.session.commit()


def set_many(values):
    for key, value in values.items():
        set_value(key, value, commit=False)
    db.session.commit()


def is_module_active(name):
    return bool(get(f"modules.{name}"))


def active_modules():
    return {m for m in MODULES if is_module_active(m)}


def setup_complete():
    return bool(get("setup_complete"))

def delete(*keys, commit=True):
    for key in keys:
        row = db.session.get(Setting, key)
        if row is not None:
            db.session.delete(row)
    if commit:
        db.session.commit()