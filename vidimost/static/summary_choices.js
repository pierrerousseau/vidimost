// Boutons de colonne et confirmation de sortie de la page « Choix des résumés ».

const form = document.getElementById("summary-form");
const columns = [...form.querySelectorAll("button[data-summary-type]")].map(
  (button) => ({
    button,
    boxes: [
      ...form.querySelectorAll(`input[name^="${button.dataset.summaryType}-"]`),
    ],
  }),
);
const initialChoices = readChoices();
let isSubmitting = false;

function readChoices() {
  return new URLSearchParams(new FormData(form)).toString();
}

function isFullyChecked(boxes) {
  return boxes.every((box) => box.checked);
}

function updateButtons() {
  for (const { button, boxes } of columns) {
    button.textContent = isFullyChecked(boxes) ? "Tout décocher" : "Tout cocher";
  }
}

function toggleColumn(boxes) {
  const isChecked = !isFullyChecked(boxes);
  for (const box of boxes) {
    box.checked = isChecked;
  }
  updateButtons();
}

function hasUnsavedChanges() {
  // Après un refus, la page montre des choix qui ne sont enregistrés nulle part.
  return "unsaved" in form.dataset || readChoices() !== initialChoices;
}

for (const { button, boxes } of columns) {
  button.addEventListener("click", () => toggleColumn(boxes));
}
form.addEventListener("change", updateButtons);
updateButtons();

form.addEventListener("submit", () => {
  isSubmitting = true;
});

// Le bouton « Page précédente » peut rendre la page telle qu'elle était à l'envoi.
window.addEventListener("pageshow", () => {
  isSubmitting = false;
});

window.addEventListener("beforeunload", (event) => {
  if (!isSubmitting && hasUnsavedChanges()) {
    event.preventDefault();
  }
});
