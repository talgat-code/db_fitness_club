const dialog = document.getElementById("confirm");
let pendingForm = null;

document.addEventListener("submit", (event) => {
  const text = event.target.dataset.confirm;
  if (!text || event.target === pendingForm) return;
  event.preventDefault();
  pendingForm = event.target;
  dialog.querySelector("p").textContent = text;
  dialog.showModal();
});

dialog.addEventListener("click", (event) => {
  if (event.target.value === "yes") pendingForm.requestSubmit();
  if (event.target.value) dialog.close();
});

dialog.addEventListener("close", () => {
  pendingForm = null;
});
