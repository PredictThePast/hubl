const overlay = document.getElementById("loading");

if (overlay) {
  const label = overlay.querySelector(".loading-text");

  document.addEventListener("submit", (event) => {
    const form = event.target;
    const message = form.dataset.loading;
    if (!message || form.dataset.submitting) return;

    event.preventDefault();
    form.dataset.submitting = "true";

    label.textContent = message;
    overlay.hidden = false;

    requestAnimationFrame(() => {
      requestAnimationFrame(() => form.submit());
    });
  });

  window.addEventListener("pageshow", () => {
    overlay.hidden = true;
    document.querySelectorAll("form[data-submitting]").forEach((f) => {
      delete f.dataset.submitting;
    });
  });
}