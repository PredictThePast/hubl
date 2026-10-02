from config import Config


def _conn():
    import libvirt
    return libvirt.open(Config.LIBVIRT_URI)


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