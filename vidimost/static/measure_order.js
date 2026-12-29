// Déplace les groupes et les mesures de la page « Modifier les mesures ». Le navigateur
// envoie les champs dans l'ordre affiché : l'ordre est donc enregistré avec eux.

const orderForm = document.querySelector("#settings-form");
const moveButtons = orderForm.querySelectorAll("[data-offset]");
const announcement = document.querySelector("#move-announcement");

// Un groupe est un <tbody>, qui contient ses mesures, et une mesure est une ligne. Tous
// deux portent leur nom dans « data-movable ».
function findMovable(button) {
  return button.closest("[data-movable]");
}

function listMovables(parent) {
  return [...parent.children].filter((child) => "movable" in child.dataset);
}

function findNeighbour(button) {
  const movable = findMovable(button);
  const movables = listMovables(movable.parentElement);
  return movables[movables.indexOf(movable) + Number(button.dataset.offset)];
}

// Un bouton vraiment désactivé perdrait le focus : au clavier, il faudrait retrouver la
// ligne dès qu'elle arrive au début ou à la fin.
function updateButtons() {
  for (const button of moveButtons) {
    button.setAttribute("aria-disabled", String(!findNeighbour(button)));
  }
}

function announcePlace(movable) {
  const movables = listMovables(movable.parentElement);
  const place = movables.indexOf(movable) + 1;
  announcement.textContent = `${movable.dataset.movable} : place ${place} sur ${movables.length}`;
}

function move(button) {
  const movable = findMovable(button);
  const neighbour = findNeighbour(button);
  if (!neighbour) {
    return;
  }
  const { top } = button.getBoundingClientRect();
  // Le voisin change de côté, et non la ligne choisie : elle garde ainsi le focus.
  if (Number(button.dataset.offset) < 0) {
    movable.after(neighbour);
  } else {
    movable.before(neighbour);
  }
  // Le bouton reste sous la souris, pour pouvoir appuyer plusieurs fois de suite.
  window.scrollBy(0, button.getBoundingClientRect().top - top);
  updateButtons();
  announcePlace(movable);
}

for (const button of moveButtons) {
  button.addEventListener("click", () => move(button));
}
updateButtons();
