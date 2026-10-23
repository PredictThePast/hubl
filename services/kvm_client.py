from services import settings


class LibvirtUnavailable(Exception):
    """Raised when libvirt is missing or not configured."""


def _conn():
    # Lazy import: libvirt-python is optional
    try:
        import libvirt
    except ImportError as e:
        raise LibvirtUnavailable("libvirt-python is not installed.") from e
    uri = (settings.get("libvirt.uri") or "").strip()
    if not uri:
        raise LibvirtUnavailable("The libvirt URI is not configured.")
    return libvirt.open(uri)


def test_connection(uri=None):
    """Used by the setup wizard's 'Test connection' button. Returns (ok, message)."""
    try:
        import libvirt
    except ImportError:
        return False, "libvirt-python is not installed."
    uri = (uri or settings.get("libvirt.uri") or "").strip()
    if not uri:
        return False, "Enter a URI (e.g. qemu:///system)."
    try:
        conn = libvirt.open(uri)
    except Exception as e:
        return False, f"Failed: {e}"
    try:
        return True, f"Connected ({conn.getType()}, {len(conn.listAllDomains())} VMs)."
    finally:
        conn.close()


def list_all():
    conn = _conn()
    try:
        vms = []
        for dom in conn.listAllDomains():
            _, max_mem, _, cpus, _ = dom.info()
            vms.append({
                "name": dom.name(),
                "active": bool(dom.isActive()),
                "cpus": cpus,
                "ram_mb": max_mem // 1024,
            })
        return vms
    finally:
        conn.close()


def run_action(name, action):
    conn = _conn()
    try:
        dom = conn.lookupByName(name)
        if action == "start":
            dom.create()
        elif action == "shutdown":
            dom.shutdown()
        elif action == "reboot":
            dom.reboot(0)
        elif action == "destroy":
            dom.destroy()
    finally:
        conn.close()