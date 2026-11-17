(() => {
  const table = document.querySelector(".data-table[data-status-url]");
  if (!table) return;

  const KEY = "hubl.vms.pending";
  const POLL_MS = 1500;
  const LIMITS = { start: 20000, shutdown: 45000, destroy: 10000, reboot: 3000 };
  const LABELS = {
    start: "Starting…", shutdown: "Shutting down…",
    destroy: "Forcing off…", reboot: "Rebooting…",
  };

  const QUEUE = "hubl.toast.queue";

  const DONE_MSG = {
    shutdown: (n) => `VM '${n}' is now powered off.`,
  };
  const GIVE_UP_MSG = {
    start: (n) => ["warning", `VM '${n}' did not start in time.`],
    shutdown: (n) => ["warning", `VM '${n}' is still running. It may be ignoring the shutdown request; try Force off.`],
    destroy: (n) => ["error", `VM '${n}' is still running after force off.`],
  };

  function queueToast(kind, text) {
    try {
      const q = JSON.parse(sessionStorage.getItem(QUEUE)) || [];
      q.push({ kind, text });
      sessionStorage.setItem(QUEUE, JSON.stringify(q));
    } catch {}
  }

  function notifyNow(kind, text) {
    if (window.hublNotify) window.hublNotify(kind, text);
    else queueToast(kind, text);
  }

  const rows = new Map(
    [...table.querySelectorAll("tr[data-vm]")].map((r) => [r.dataset.vm, r]),
  );

  function load() {
    try {
      const v = JSON.parse(localStorage.getItem(KEY));
      return v && typeof v === "object" ? v : {};
    } catch { return {}; }
  }
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(pending)); } catch {} };

  // True when the page was rendered with the VM already in the target state
  function alreadyDone(name, p) {
    const active = rows.get(name)?.dataset.active === "1";
    if (p.op === "start") return active;
    if (p.op === "shutdown" || p.op === "destroy") return !active;
    return false;
  }

  let pending = load();

  const params = new URLSearchParams(location.search);
  const qName = params.get("pending");
  const qOp = params.get("op");
  if (qName && LIMITS[qOp]) {
    pending[qName] = { op: qOp, ts: Date.now() };
    history.replaceState(null, "", location.pathname);
  }
  
  const startedAt = Date.now();
  for (const [name, p] of Object.entries(pending)) {
    const finished = alreadyDone(name, p);

    if (finished && name === qName && DONE_MSG[p.op]) {
      queueToast("success", DONE_MSG[p.op](name));
    }

    if (
      !rows.has(name) ||
      !LIMITS[p.op] ||
      startedAt - p.ts > LIMITS[p.op] + 10000 ||
      finished
    ) {
      delete pending[name];
    }
  }
  save();

  function note(row) {
    let el = row.querySelector(".pending-note");
    if (!el) {
      el = document.createElement("span");
      el.className = "pending-note";
      const spin = document.createElement("span");
      spin.className = "mini-spinner";
      spin.setAttribute("aria-hidden", "true");
      el.append(spin, document.createElement("span"));
      row.querySelector(".actions")?.prepend(el);
    }
    return el;
  }

  function mark(name, p) {
    const row = rows.get(name);
    if (!row) return;
    row.classList.add("is-pending");
    row.dataset.op = p.op;
    const el = note(row);
    el.classList.remove("warn");
    el.lastChild.textContent = LABELS[p.op];
  }


  function giveUp(name) {
    const row = rows.get(name);
    if (!row) return;
    row.classList.remove("is-pending");
    row.querySelector(".pending-note")?.remove();
  }

  let timer = null;
  let failures = 0;

  function startPolling() {
    if (timer || !Object.keys(pending).length) return;
    failures = 0;
    timer = setInterval(tick, POLL_MS);
    tick();
  }

  function stopPolling() {
    clearInterval(timer);
    timer = null;
  }

  async function tick() {
    let active = null;
    try {
      const res = await fetch(table.dataset.statusUrl, {
        headers: { Accept: "application/json" },
        credentials: "same-origin",
      });
      if (res.ok) { active = (await res.json()).vms; failures = 0; }
      else failures += 1;
    } catch { failures += 1; }

    if (failures >= 5) {
      for (const [name] of Object.entries(pending)) giveUp(name);
      pending = {};
      save();
      stopPolling();
      notifyNow("error", "Lost contact with the server while waiting for the VMs.");
      return;
    }

    const t = Date.now();
    const stored = load();
    let reload = false;
    for (const [name, p] of Object.entries(pending)) {
      const isActive = active ? active[name] : undefined;
      const done =
        (p.op === "start" && isActive === true) ||
        ((p.op === "shutdown" || p.op === "destroy") && isActive === false);
      const expired = t - p.ts > LIMITS[p.op];
      // Another tab may already have handled (and announced) this one
      const owned = name in stored;

      if (done || (expired && p.op === "reboot")) {
        delete pending[name];
        if (done && owned && DONE_MSG[p.op]) queueToast("success", DONE_MSG[p.op](name));
        reload = true;
      } else if (expired) {
        delete pending[name];
        giveUp(name);
        const g = GIVE_UP_MSG[p.op];
        if (owned && g) notifyNow(...g(name));
      }
    }
    save();

    if (reload) { location.reload(); return; }
    if (!Object.keys(pending).length) stopPolling();
  }

  // Another tab changed the pending list
  window.addEventListener("storage", (ev) => {
    if (ev.key !== KEY) return;
    const next = load();

    const removed = Object.keys(pending).some((n) => !(n in next));
    if (removed) { location.reload(); return; }

    for (const [name, p] of Object.entries(next)) {
      if (!(name in pending)) mark(name, p);
    }
    pending = next;
    startPolling();
  });

  Object.entries(pending).forEach(([name, p]) => mark(name, p));
  startPolling();
})();