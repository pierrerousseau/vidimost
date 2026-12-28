# Plan : Colorer les valeurs hautes et basses

- **Origine :** [Colorer les valeurs hautes et basses](../specs/colorer-valeurs.md)
- **Statut :** Terminé
- **Mis à jour le :** 2026-12-28

## Approche

La page de choix reprend la forme de « Choix des résumés ». L'échelle et la nuance se calculent en Python, dans un module sans accès à la base, et les cases reçoivent une classe CSS par nuance : une couleur écrite dans chaque case alourdirait la page. Un prototype sur trois ans et 50 mesures pondérées montre que la vue « Semaines » ne tient pas `CA-12` si elle garde toutes ses lignes, d'où l'étape 1.

ADR appliqués : [0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md) (HTML rendu par le serveur, peu de JavaScript), [0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md) (requêtes réunies et testées).

## Étapes

- [x] **1. La vue « Semaines » montre une année à la fois**
  - Modifications : `vidimost/repository.py` (résultats d'une seule année), `vidimost/web.py`, `vidimost/templates/summaries.html`, liens des années repris de la vue « Jours », specs et tests associés
  - Vérification : tests : année la plus récente par défaut, semaine `2025-S01` dans l'année 2025, années proposées, année sans journée, résultats et progressions identiques à ceux d'avant ; temps d'affichage mesuré
  - Critères : `CA-12` (préparation), `CA-16`
- [x] **2. Une seule confirmation de sortie sert à toutes les pages**
  - Modifications : nouveau script partagé dans `vidimost/static/`, tiré de `summary_choices.js` et de `day.js`, qui n'est plus trompé par « Page précédente »
  - Vérification : essais dans Chromium et Firefox sur « Journée » et « Choix des résumés » : sortie avec et sans changement, après un refus, après un enregistrement suivi de « Page précédente »
  - Critères : `CA-14` (préparation)
- [x] **3. La page « Choix des couleurs » enregistre les couleurs de chaque mesure**
  - Modifications : `vidimost/repository.py`, `vidimost/forms.py`, `vidimost/web.py`, nouveau gabarit, lien depuis « Mesures », tests associés
  - Vérification : tests : mesures présentes, choix enregistrés et relus, couleur inconnue, autre site, mesure créée entre-temps, aucune mesure ; essai au clavier et noms annoncés
  - Critères : `CA-1`, `CA-2`, `CA-13`, `CA-14`, `CA-15`
- [x] **4. L'échelle et la nuance d'un nombre se calculent**
  - Modifications : nouveau module `vidimost/shades.py` et ses tests, `vidimost/static/style.css` (teintes), `tests/test_style.py`
  - Vérification : tests avec les exemples de la spec : extrêmes, milieu blanc ou coloré, médiane égale à un extrême, valeurs toutes égales, résultat hors de l'échelle, contraste de chaque nuance
  - Critères : `CA-3`, `CA-4`, `CA-5`, `CA-9`, `CA-11` (contraste)
- [x] **5. La vue « Jours » se colore**
  - Modifications : `vidimost/repository.py` (nombres de chaque mesure), `vidimost/day_table.py`, `vidimost/web.py`, `vidimost/templates/day_values.html`, tests associés
  - Vérification : tests des cases colorées, blanches, sans valeur et à zéro, et après une correction ; captures d'écran
  - Critères : `CA-6`, `CA-8`, `CA-10`, `CA-11`
- [x] **6. Les vues « Semaines », « Mois » et « Années » se colorent**
  - Modifications : `vidimost/repository.py` (étendue des progressions), `vidimost/summary_table.py`, `vidimost/web.py`, `vidimost/templates/summaries.html`, tests associés
  - Vérification : tests : même nuance pour un même nombre dans toutes les vues, échelle de progression commune, moyenne pondérée hors de l'échelle ; temps d'affichage mesuré sur trois ans et 50 mesures colorées
  - Critères : `CA-6`, `CA-7`, `CA-8`, `CA-9`, `CA-10`, `CA-12`
- [x] **7. Le gris s'ajoute aux couleurs**
  - Modifications : nouvelle migration `0003_gray_color.sql`, `docs/datamodel/` (`dd.md`, `mpd.md`, `schema.sql`), `vidimost/repository.py`, `vidimost/display.py`, `vidimost/static/style.css`, spec et tests associés
  - Vérification : tests : base en version 1 ou 2 mise à jour sans perte, gris accepté, contraste de chaque nuance ; essai sur une copie en mémoire de la base réelle
  - Critères : `CA-1`, `CA-2`, `CA-11`, `CA-17`
- [x] **8. Le `README.md` explique les couleurs, et le rendu est essayé**
  - Modifications : `README.md`, `docs/differe.md`
  - Vérification : essai complet dans Chromium et Firefox : choix, quatre vues, contour sous la souris, clavier
  - Critères : `CA-11`, `CA-15`

## Décisions et écarts

- Limiter la vue « Semaines » à une année ? Oui : la spec le dit maintenant (`CA-16`), et les liens des années sont ceux de la vue « Jours ». Mesures du 2026-12-28, machine chargée, même base : 2,5 s aujourd'hui sans couleurs, 3,3 s avec, et 2,2 s avec couleurs sur une année, avant toute optimisation du calcul.
- Corriger à l'étape 2 la remarque de `docs/differe.md` sur la confirmation de sortie demandée à tort après « Page précédente » ? Oui : la nouvelle page reprendrait sinon le même défaut.
- Choisir la nuance d'un résumé d'après son résultat exact ou d'après le nombre affiché ? D'après le nombre affiché, donc arrondi : sans décimale, 2,6 et 3,4 s'affichent tous deux « 3 » et auraient sinon deux nuances, contre `CA-6`. L'échelle des progressions est arrondie de la même façon, pour que la plus forte ait la teinte extrême (`CA-7`).
- Ajouter « gris ou noir » aux couleurs ? Le gris, demandé après l'étape 6 (`CA-17`). Le noir est écarté : le nombre y serait illisible, contre `CA-11`. La base du développeur étant déjà en version 2, le gris passe par une nouvelle migration, et non par une correction de la précédente.
- Accepter `CA-15` sans essai avec un vrai lecteur d'écran ? Oui : le clavier et les noms annoncés par chaque liste ont été contrôlés dans Chromium et Firefox.
