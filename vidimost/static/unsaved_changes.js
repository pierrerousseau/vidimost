// Demande une confirmation avant de quitter un formulaire dont les changements ne sont
// pas enregistrés. À charger après ce formulaire, le seul de sa page à les enregistrer.

const watchedForm = document.querySelector('form[method="post"]');
// Retient, d'une page à l'autre, le formulaire dont le dernier envoi a réussi. Dans
// Firefox, une page rendue par « Page précédente » lit un sessionStorage périmé.
// `saved_comment.js` se sert de la même clé.
const SAVED_FORM_KEY = "savedForm";
const initialInput = readInitialInput();
let isSubmitting = false;

function readInput(form) {
  return new URLSearchParams(new FormData(form)).toString();
}

function readInitialInput() {
  // Le navigateur a pu remettre une ancienne saisie avant l'exécution de ce script :
  // seule une copie remise à zéro donne les valeurs reçues du serveur.
  const copy = watchedForm.cloneNode(true);
  copy.reset();
  return readInput(copy);
}

function hasUnsavedChanges() {
  // Après un refus, la page montre une saisie qui n'est enregistrée nulle part.
  return "unsaved" in watchedForm.dataset || readInput(watchedForm) !== initialInput;
}

function isBackOrForward(event) {
  const [navigation] = performance.getEntriesByType("navigation");
  return event.persisted || navigation.type === "back_forward";
}

if ("saved" in watchedForm.dataset) {
  localStorage.setItem(SAVED_FORM_KEY, watchedForm.action);
}

watchedForm.addEventListener("submit", () => {
  isSubmitting = true;
  localStorage.removeItem(SAVED_FORM_KEY);
});

// Le bouton « Page précédente » rend la page telle qu'elle était avant l'envoi. Elle
// n'est rechargée que si l'envoi a réussi : sinon, la saisie serait perdue.
window.addEventListener("pageshow", (event) => {
  isSubmitting = false;
  const isSaved = localStorage.getItem(SAVED_FORM_KEY) === watchedForm.action;
  if (isSaved && isBackOrForward(event)) {
    localStorage.removeItem(SAVED_FORM_KEY);
    // Sans cela, la page demanderait une confirmation avant de se recharger.
    isSubmitting = true;
    location.reload();
  }
});

window.addEventListener("beforeunload", (event) => {
  if (!isSubmitting && hasUnsavedChanges()) {
    event.preventDefault();
  }
});
