const view = document.getElementById("log-view");

if (view) {
  const wrapBtn = document.getElementById("log-wrap");
  const copyBtn = document.getElementById("log-copy");
  const bottomBtn = document.getElementById("log-bottom");

  const maxScroll = () => document.documentElement.scrollHeight - window.innerHeight;
  const atBottom = () => window.scrollY >= maxScroll() - 8;

  const syncJumpBtn = () => {
    bottomBtn.disabled = maxScroll() <= 8;
    bottomBtn.textContent = atBottom() ? "↑ Top" : "↓ Bottom";
  };

  bottomBtn.addEventListener("click", () => {
    window.scrollTo({
      top: atBottom() ? 0 : document.documentElement.scrollHeight,
      behavior: "smooth",
    });
  });

  window.addEventListener("scroll", syncJumpBtn, { passive: true });
  window.addEventListener("resize", syncJumpBtn);

  window.scrollTo({ top: document.documentElement.scrollHeight });
  syncJumpBtn();

  wrapBtn.addEventListener("click", () => {
    const on = view.classList.toggle("wrap");
    wrapBtn.setAttribute("aria-pressed", String(on));
    syncJumpBtn();
  });

  copyBtn.addEventListener("click", async () => {
    let label = "Copied";

    if (navigator.clipboard && window.isSecureContext) {
      try {
        await navigator.clipboard.writeText(view.textContent);
      } catch {
        label = "Failed";
      }
    } else {
      const range = document.createRange();
      range.selectNodeContents(view);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      view.focus();
      label = "Press Ctrl+C";
    }

    copyBtn.textContent = label;
    setTimeout(() => { copyBtn.textContent = "Copy"; }, 2000);
  });

  const search = document.getElementById("log-search");
  const filterBtn = document.getElementById("log-filter");
  const count = document.getElementById("log-count");
  const lines = view.textContent.replace(/\n$/, "").split("\n");

  filterBtn.disabled = true;

  const render = () => {
    const q = search.value.trim().toLowerCase();
    filterBtn.disabled = !q;
    if (!q) filterBtn.setAttribute("aria-pressed", "false");

    const only = filterBtn.getAttribute("aria-pressed") === "true";
    const frag = document.createDocumentFragment();
    let hits = 0;

    for (const line of lines) {
      const lower = line.toLowerCase();
      if (q && only && !lower.includes(q)) continue;
      let pos = 0, i;
      while (q && (i = lower.indexOf(q, pos)) !== -1) {
        frag.append(line.slice(pos, i));
        const m = document.createElement("mark");
        m.textContent = line.slice(i, i + q.length);
        frag.append(m);
        hits++;
        pos = i + q.length;
      }
      frag.append(line.slice(pos), "\n");
    }

    view.replaceChildren(frag);
    count.textContent = q ? `${hits} match${hits === 1 ? "" : "es"}` : "";
    syncJumpBtn();
  };

  search.addEventListener("input", render);
  filterBtn.addEventListener("click", () => {
    const on = filterBtn.getAttribute("aria-pressed") !== "true";
    filterBtn.setAttribute("aria-pressed", String(on));
    render();
  });
  search.addEventListener("keydown", (e) => {
    if (e.key !== "Enter") return;
    const marks = [...view.querySelectorAll("mark")];
    if (!marks.length) return;
    const cur = view.querySelector("mark.current");
    const next = marks[(marks.indexOf(cur) + (e.shiftKey ? -1 : 1) + marks.length) % marks.length];
    cur?.classList.remove("current");
    next.classList.add("current");
    next.scrollIntoView({ block: "center" });
  });


}


