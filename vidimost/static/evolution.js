// Lecture des points du graphique, à la souris ou au clavier. Le graphique se présente
// comme un curseur : un lecteur d'écran annonce « aria-valuetext » à chaque déplacement.

const chart = document.querySelector(".chart");
const marker = document.getElementById("marker");
const reading = document.getElementById("reading");
const points = [...chart.querySelectorAll("[data-label]")].map((shape) => {
  const { x, y, width, height } = shape.getBBox();
  return { x: x + width / 2, y: y + height / 2, label: shape.dataset.label };
});
// La page montre déjà le dernier point.
let current = points.length - 1;

function showPoint(index) {
  const point = points[index];
  current = index;
  marker.setAttribute("cx", point.x);
  marker.setAttribute("cy", point.y);
  chart.setAttribute("aria-valuenow", index + 1);
  chart.setAttribute("aria-valuetext", point.label);
  reading.textContent = point.label;
}

function findNearestPoint(clientX) {
  const { left, width } = chart.getBoundingClientRect();
  // Le dessin est agrandi ou réduit à la largeur de la page.
  const x = ((clientX - left) / width) * chart.viewBox.baseVal.width;
  const distances = points.map((point) => Math.abs(point.x - x));
  return distances.indexOf(Math.min(...distances));
}

function findPointForKey(key) {
  switch (key) {
    case "ArrowLeft":
      return Math.max(current - 1, 0);
    case "ArrowRight":
      return Math.min(current + 1, points.length - 1);
    case "Home":
      return 0;
    case "End":
      return points.length - 1;
    default:
      return null;
  }
}

chart.addEventListener("mousemove", (event) => {
  showPoint(findNearestPoint(event.clientX));
});

chart.addEventListener("keydown", (event) => {
  // Alt+Gauche, par exemple, revient à la page précédente.
  if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) {
    return;
  }
  const index = findPointForKey(event.key);
  if (index !== null) {
    event.preventDefault();
    showPoint(index);
  }
});
