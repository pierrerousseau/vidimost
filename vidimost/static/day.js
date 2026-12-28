// Curseur et clavier de la page « Journée ».

const form = document.getElementById("day-form");
const fields = [...form.querySelectorAll("input, textarea")];

function focusField(field) {
  field.focus();
  // Comme avec Tab : taper remplace l'ancienne valeur. Le commentaire, lui, se
  // complète plus souvent qu'il ne se remplace.
  if (field.matches("input")) {
    field.select();
  }
}

function focusNextField(field) {
  focusField(fields[fields.indexOf(field) + 1]);
}

form.addEventListener("keydown", (event) => {
  // Pendant une composition (accents, autres alphabets), Entrée valide le caractère.
  if (event.key !== "Enter" || event.isComposing) {
    return;
  }
  if (event.ctrlKey) {
    event.preventDefault();
    form.requestSubmit();
  } else if (event.target.matches("input")) {
    event.preventDefault();
    focusNextField(event.target);
  }
});

// Après un refus, le navigateur place déjà le curseur dans le champ à corriger.
if (!("unsaved" in form.dataset)) {
  focusField(fields[0]);
}
