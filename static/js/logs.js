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
}