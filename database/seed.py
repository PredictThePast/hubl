from .extensions import db
from .models import Permission, Role

PERMISSIONS = {
    "containers.view": "View containers",
    "containers.control": "Start, stop and restart containers",
    "containers.logs": "Read container logs",
    "containers.create": "Create containers and compose stacks",
    "containers.edit": "Edit compose files and redeploy stacks",
    "vms.view": "View virtual machines",
    "vms.control": "Start, shut down and reboot VMs",
    "vms.destroy": "Force power off VMs",
    "bookmarks.view": "View bookmarks",
    "bookmarks.edit": "Add, edit and remove bookmarks",
    "users.manage": "Manage users and roles",
    "settings.manage": "Change Hubl settings",
    "audit.view": "View the audit log",
    
}

VIEW_ONLY = [c for c in PERMISSIONS if c.endswith(".view")] + ["containers.logs"]

DEFAULT_ROLES = {
    "admin": ("Full access", list(PERMISSIONS)),
    "operator": (
        "Control containers and VMs",
        VIEW_ONLY + ["containers.control", "vms.control", "bookmarks.edit"],
    ),
    "viewer": ("Read-only access", VIEW_ONLY),
}

def seed():
    perms = {p.code: p for p in Permission.query.all()}
    for code, desc in PERMISSIONS.items():
        if code in perms:
            perms[code].description = desc
        else:
            perms[code] = Permission(code=code, description=desc)
            db.session.add(perms[code])
    db.session.flush()

    for name, (desc, codes) in DEFAULT_ROLES.items():
        role = Role.query.filter_by(name=name).first()
        if role is None:
            role = Role(name=name, description=desc, is_system=True)
            role.permissions = [perms[c] for c in codes]
            db.session.add(role)

    admin = Role.query.filter_by(name="admin").first()
    admin.permissions = list(perms.values())
    db.session.commit()