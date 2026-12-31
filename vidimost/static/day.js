// Curseur et clavier de la page « Journée » et de celle du commentaire d'une période.

const form = document.querySelector('form[method="post"]');
const fields = [...form.querySelectorAll("input, textarea")];

function focusField(field) {
  field.focus();
  // Comme avec Tab : taper remplace l'ancienne valeur.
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

// Des commentaires se complètent plus souvent qu'ils ne se remplacent : le curseur y est
// à la fin, même si on y arrive avec Tab. Le navigateur le mettrait au début.
for (const field of form.querySelectorAll("textarea")) {
  field.setSelectionRange(field.value.length, field.value.length);
}

// Après un refus, le navigateur place déjà le curseur dans le champ à corriger.
if (!("unsaved" in form.dataset)) {
  focusField(fields[0]);
}
