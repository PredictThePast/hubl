# Endpoints any logged-in user may call (login/logout/static are also handled elsewhere)
ALWAYS_ALLOWED = {"static", "auth.login", "auth.logout"}

# endpoint -> required permission code (None = any logged-in user)
ENDPOINT_PERMISSIONS = {
    "home.index": None,
    "settings.index": None,
    "containers.list_all": "containers.view",
    "containers.logs": "containers.logs",
    "vms.list_all": "vms.view",
    "vms.status": "vms.view",
}


def required_permission(endpoint, view_args):
    """Return (known, code). known=False means the endpoint is not mapped (deny)."""
    if endpoint == "containers.run_action":
        return True, "containers.control"
    if endpoint in ("containers.stack_new", "containers.stack_create"):
        return True, "containers.create"
    if endpoint in ("containers.stack_list", "containers.stack_edit", "containers.stack_validate", "containers.stack_deploy"):
        return True, "containers.edit"
    if endpoint == "vms.run_action":
        action = (view_args or {}).get("action", "").lower()
        return True, "vms.destroy" if action == "destroy" else "vms.control"
    if endpoint in ENDPOINT_PERMISSIONS:
        return True, ENDPOINT_PERMISSIONS[endpoint]
    if endpoint.startswith("settings.audit"):
        return True, "audit.view"
    if endpoint.startswith("settings."):
        return True, "users.manage"
        
    return False, None