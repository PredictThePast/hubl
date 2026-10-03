const overlay = document.getElementById("loading");
const dialog = document.getElementById("confirm-dialog");
const loadingLabel = overlay ? overlay.querySelector(".loading-text") : null;

let pendingForm = null;

function sendForm(form) {
  form.dataset.submitting = "true";

  if (overlay && form.dataset.loading) {
    loadingLabel.textContent = form.dataset.loading;
    overlay.hidden = false;
  }

  requestAnimationFrame(() => {
    requestAnimationFrame(() => form.submit());
  });
}

function askConfirmation(form) {
  if (!dialog || typeof dialog.showModal !== "function") {
    if (window.confirm(form.dataset.confirm)) {
      form.dataset.confirmed = "true";
      sendForm(form);
    }
    return;
  }

  pendingForm = form;
  dialog.returnValue = "";
  dialog.querySelector("#confirm-title").textContent =
    form.dataset.confirmTitle || "Are you sure?";
  dialog.querySelector("#confirm-text").textContent = form.dataset.confirm;
  dialog.querySelector("#confirm-ok").textContent =
    form.dataset.confirmLabel || "Confirm";
  dialog.showModal();
}

document.addEventListener("submit", (event) => {
  const form = event.target;
  if (event.defaultPrevented || form.dataset.submitting) return;

  const needsConfirm = form.dataset.confirm && !form.dataset.confirmed;
  if (!needsConfirm && !form.dataset.loading) return;

  event.preventDefault();

  if (needsConfirm) {
    askConfirmation(form);
  } else {
    sendForm(form);
  }
});

if (dialog) {
  dialog.addEventListener("close", () => {
    const form = pendingForm;
    pendingForm = null;
    if (form && dialog.returnValue === "confirm") {
      form.dataset.confirmed = "true";
      sendForm(form);
    }
  });

  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close("cancel");
  });
}

window.addEventListener("pageshow", () => {
  if (overlay) overlay.hidden = true;
  document.querySelectorAll("form[data-submitting], form[data-confirmed]").forEach((f) => {
    delete f.dataset.submitting;
    delete f.dataset.confirmed;
  });
});