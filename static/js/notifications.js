(() => {
  const root = document.getElementById("notif");
  if (!root) return;

  const KEY = `hubl.notifications.${root.dataset.user}`;
  const MAX = 50;
  const KINDS = new Set(["success", "error", "warning", "info"]);

  const btn = document.getElementById("notif-btn");
  const badge = document.getElementById("notif-badge");
  const panel = document.getElementById("notif-panel");
  const list = document.getElementById("notif-list");
  const empty = document.getElementById("notif-empty");
  const clearBtn = document.getElementById("notif-clear");

  const fmt = new Intl.DateTimeFormat(undefined, {
    day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit",
  });

  function load() {
    try {
      const v = JSON.parse(localStorage.getItem(KEY));
      return Array.isArray(v) ? v : [];
    } catch { return []; }
  }

  function save() {
    try { localStorage.setItem(KEY, JSON.stringify(items.slice(0, MAX))); } catch {}
  }

  let items = load();

  const incoming = JSON.parse(document.getElementById("flash-data")?.textContent || "[]");
  if (incoming.length) {
    const now = Date.now();
    const fresh = incoming.map(([category, text], i) => {
      const kind = category === "danger" ? "error" : category;
      return { id: `${now}-${i}`, kind: KINDS.has(kind) ? kind : "info", text, ts: now, read: false };
    }).reverse();
    items = [...fresh, ...items].slice(0, MAX);
    save();
  }

  function renderBadge() {
    const unread = items.filter((n) => !n.read).length;
    badge.hidden = unread === 0;
    badge.textContent = unread > 9 ? "9+" : String(unread);
    btn.setAttribute("aria-label", unread ? `Notifications (${unread} unread)` : "Notifications");
  }

  function renderList() {
    list.replaceChildren(...items.map((n) => {
      const li = document.createElement("li");
      li.className = "notif-item" + (n.read ? "" : " unread");
      li.dataset.kind = n.kind;

      const text = document.createElement("p");
      text.className = "notif-text";
      text.textContent = n.text;

      const time = document.createElement("time");
      time.className = "notif-time";
      time.dateTime = new Date(n.ts).toISOString();
      time.textContent = fmt.format(new Date(n.ts));

      const del = document.createElement("button");
      del.type = "button";
      del.className = "notif-dismiss";
      del.setAttribute("aria-label", "Dismiss notification");
      del.textContent = "×";
      del.addEventListener("click", (ev) => {
        ev.stopPropagation();
        items = items.filter((x) => x.id !== n.id);
        save();
        render();
      });

      li.append(text, time, del);
      return li;
    }));
    empty.hidden = items.length > 0;
    clearBtn.hidden = items.length === 0;
  }

  function render() { renderBadge(); renderList(); }

  function open() {
    panel.hidden = false;
    btn.setAttribute("aria-expanded", "true");
    renderList();
    items.forEach((n) => { n.read = true; });
    save();
    renderBadge();
  }

  function close() {
    panel.hidden = true;
    btn.setAttribute("aria-expanded", "false");
  }

  btn.addEventListener("click", () => (panel.hidden ? open() : close()));

  clearBtn.addEventListener("click", () => {
    items = [];
    save();
    render();
  });

  document.addEventListener("click", (ev) => {
    if (!panel.hidden && !root.contains(ev.target)) close();
  });

  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape" && !panel.hidden) { close(); btn.focus(); }
  });

  window.addEventListener("storage", (ev) => {
    if (ev.key === KEY) { items = load(); render(); }
  });

  render();
})();