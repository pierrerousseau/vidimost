// Affiche ou masque, sous une ligne de la page « Résumés », les commentaires dont elle
// porte le bouton.

document.querySelector(".summary-table").addEventListener("click", (event) => {
  const button = event.target.closest("button[aria-controls]");
  if (!button) {
    return;
  }
  const row = document.getElementById(button.getAttribute("aria-controls"));
  row.hidden = !row.hidden;
  button.setAttribute("aria-expanded", String(!row.hidden));
});
