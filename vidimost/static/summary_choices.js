// Boutons de colonne de la page « Choix des résumés ».

const form = document.getElementById("summary-form");
const columns = [...form.querySelectorAll("button[data-summary-type]")].map(
  (button) => ({
    button,
    boxes: [
      ...form.querySelectorAll(`input[name^="${button.dataset.summaryType}-"]`),
    ],
  }),
);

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

for (const { button, boxes } of columns) {
  button.addEventListener("click", () => toggleColumn(boxes));
}
form.addEventListener("change", updateButtons);
updateButtons();
