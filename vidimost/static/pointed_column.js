// Entoure la colonne sous la souris dans les tableaux de la page « Résumés ». Le CSS
// suffit pour la ligne, mais il ne sait pas désigner une colonne.

const table = document.querySelector(".summary-table");
const titleRow = table.tHead.rows[table.tHead.rows.length - 1];
const NO_COLUMN = -1;
// La période ou la date est en tête de chaque ligne, mais son titre n'est pas dans la
// dernière ligne de titres. Elle n'a pas de contour.
const LEADING_CELLS = 1;
let pointedColumn = NO_COLUMN;

function findColumn(cell) {
  if (cell.parentElement === titleRow) {
    return cell.cellIndex;
  }
  // Un titre de groupe ou de mesure peut couvrir plusieurs colonnes.
  if (table.tHead.contains(cell)) {
    return NO_COLUMN;
  }
  return Math.max(cell.cellIndex - LEADING_CELLS, NO_COLUMN);
}

function listCells(column) {
  if (column === NO_COLUMN) {
    return [];
  }
  // Une ligne de commentaires n'a qu'une case, sur toute la largeur.
  const rows = [...table.tBodies[0].querySelectorAll("tr:not(.comments)")];
  return [titleRow.cells[column], ...rows.map((row) => row.cells[column + LEADING_CELLS])];
}

function pointColumn(column) {
  if (column === pointedColumn) {
    return;
  }
  for (const cell of listCells(pointedColumn)) {
    cell.classList.remove("pointed");
  }
  for (const cell of listCells(column)) {
    cell.classList.add("pointed");
  }
  pointedColumn = column;
}

table.addEventListener("mouseover", (event) => {
  const cell = event.target.closest("th, td");
  pointColumn(cell ? findColumn(cell) : NO_COLUMN);
});
table.addEventListener("mouseleave", () => pointColumn(NO_COLUMN));
