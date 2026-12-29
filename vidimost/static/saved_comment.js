// Prévient `unsaved_changes.js` que le commentaire d'une période est enregistré. Les
// autres formulaires le font eux-mêmes, car leur page réapparaît après l'envoi ; ici,
// c'est le tableau des résumés.

const message = document.querySelector('.summary-table [role="status"]');

// Une adresse modifiée à la main peut désigner une période absente du tableau.
if (message) {
  // La page de la période et son formulaire ont la même adresse.
  const link = message.closest("tr").querySelector(".period a");
  localStorage.setItem("savedForm", link.href);
}
