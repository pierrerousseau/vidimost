# Plan : Repérer la ligne et la colonne sous la souris

- **Origine :** [Repérer la ligne et la colonne sous la souris](../specs/reperer-ligne-colonne.md)
- **Statut :** Terminé
- **Mis à jour le :** 2026-12-27

## Approche

Le contour est une ombre intérieure des cases, qui ne change ni leur fond ni leur taille, et que les titres fixes portent eux aussi quand le tableau défile. Le CSS seul entoure la ligne. Il ne sait pas désigner une colonne d'après la case survolée : un petit script, commun à toutes les vues, marque les cases de cette colonne ([ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md)). Le HTML des cases reste le même, pour ne pas alourdir la page des semaines. Aucune dépendance.

## Étapes

- [x] **1. La ligne sous la souris est entourée, sans changer de fond**
  - Modifications : `vidimost/static/style.css`
  - Vérification : essai jetable dans Chromium : ligne entière entourée depuis un résultat ou un nom de période, aucune ligne depuis un titre, fond et taille des cases inchangés, contour visible sur la période fixe après défilement
  - Critères : préparation de `CA-1` à `CA-4`
- [x] **2. La colonne sous la souris est entourée elle aussi**
  - Modifications : nouveau script, `vidimost/static/style.css`, pages des résumés et des jours, test associé
  - Vérification : test : script servi et chargé par toutes les vues ; essai dans Chromium sur les semaines et les jours : colonne entière depuis un résultat, colonne seule depuis le titre du résumé ou, pour les jours, de la mesure, rien depuis un titre de groupe ou un titre qui couvre plusieurs colonnes, disparition en quittant le tableau, défilement sans bouger la souris
  - Critères : `CA-1`, `CA-2`, `CA-3`, `CA-4`
- [x] **3. Le parcours complet est essayé et les documents sont à jour**
  - Modifications : `README.md`, défauts trouvés
  - Vérification : essai dans Chromium avec le vrai serveur et une base jetable de trois ans de journées et 50 mesures à trois résumés, sans toucher à `data/` : délai du contour, temps d'affichage des semaines comparé à celui d'avant ce travail, contrastes calculés sur les fonds du tableau et les quatre teintes pâles, contour et titres fixes après défilement dans les deux sens
  - Critères : `CA-5`, `CA-6`, `CA-7`, contrôle d'ensemble de `CA-1` à `CA-4`

## Décisions et écarts

- Étape 2 : les filets horizontaux coupaient le contour de la colonne d'un pixel à chaque ligne, car une ombre intérieure ne couvre pas la bordure de sa case. Les deux bouts du filet sont donc foncés dans la colonne entourée.
- Étape 3 : sur trois ans de journées et 50 mesures à trois résumés, le contour apparaît en 50 ms au plus. Les semaines s'affichent en 1,43 s (médiane), contre 1,44 s avant ce travail.
