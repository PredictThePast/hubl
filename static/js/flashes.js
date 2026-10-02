document.querySelectorAll(".toast").forEach((toast) => {
  const dismiss = () => {
    if (toast.classList.contains("toast-out")) return;
    toast.classList.add("toast-out");
    setTimeout(() => toast.remove(), 220);
  };

  const closeButton = toast.querySelector(".toast-close");
  if (closeButton) closeButton.addEventListener("click", dismiss);

  if (!toast.classList.contains("toast-error")) {
    setTimeout(dismiss, 5000);
  }
});