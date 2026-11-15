(() => {
  const root = document.getElementById("audit-app");
  if (!root) return;

  const eventsUrl = root.dataset.eventsUrl;
  const form = root.querySelector(".audit-filters");
  const table = document.getElementById("audit-table");
  const rows = document.getElementById("audit-rows");
  const empty = document.getElementById("audit-empty");
  const pager = document.getElementById("audit-pager");
  const count = document.getElementById("audit-count");

  const fmt = new Intl.DateTimeFormat(undefined, {
    day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit", second: "2-digit",
  });

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function renderRow(e) {
    const row = el("div", "audit-row");
    const time = el("time", null, fmt.format(new Date(e.created_at)));
    time.dateTime = e.created_at;
    time.title = e.created_at;

    const badgeWrap = el("span");
    const badge = el("span", "badge badge-info", e.action);
    if (e.meta && Object.keys(e.meta).length) badge.title = JSON.stringify(e.meta);
    badgeWrap.appendChild(badge);

    row.append(
      time,
      el("span", "audit-user", e.username),
      badgeWrap,
      el("span", "audit-target", `${e.target_type}: ${e.target_name || "-"}`),
      el("span", "audit-ip", e.ip || "-"),
    );
    return row;
  }

  function renderPager(data) {
    pager.replaceChildren();
    if (data.pages <= 1) { pager.hidden = true; return; }
    if (data.has_prev) pager.appendChild(pagerLink("« Prev", data.page - 1));
    pager.appendChild(el("span", null, `Page ${data.page} of ${data.pages}`));
    if (data.has_next) pager.appendChild(pagerLink("Next »", data.page + 1));
    pager.hidden = false;
  }

  function pagerLink(label, page) {
    const a = el("a", null, label);
    a.href = "#";
    a.addEventListener("click", (ev) => { ev.preventDefault(); load(page); });
    return a;
  }

  function currentParams(page) {
    const fd = new FormData(form);
    const p = new URLSearchParams();
    const q = (fd.get("q") || "").trim();
    const action = fd.get("action") || "";
    if (q) p.set("q", q);
    if (action) p.set("action", action);
    if (page > 1) p.set("page", page);
    return p;
  }

  async function load(page = 1) {
    const params = currentParams(page);
    history.replaceState(null, "", `${location.pathname}${params.size ? "?" + params : ""}`);
    try {
      const res = await fetch(`${eventsUrl}?${params}`, {
        headers: { Accept: "application/json" },
        credentials: "same-origin",
      });
      if (!res.ok) throw new Error(res.status);
      const data = await res.json();

      count.textContent = `${data.total} event${data.total === 1 ? "" : "s"}`;
      rows.replaceChildren(...data.events.map(renderRow));
      table.hidden = data.events.length === 0;
      empty.hidden = data.events.length !== 0;
      renderPager(data);
    } catch (err) {
      count.textContent = "Could not load events.";
      table.hidden = true;
      pager.hidden = true;
    }
  }

  let timer;
  form.addEventListener("submit", (ev) => { ev.preventDefault(); load(1); });
  form.querySelector("select").addEventListener("change", () => load(1));
  form.querySelector("input[type=search]").addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(() => load(1), 250);
  });
  load(parseInt(root.dataset.page, 10) || 1);
})();