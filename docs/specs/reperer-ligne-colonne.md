# Spec : Repérer la ligne et la colonne sous la souris

- **Statut :** Contrôlée
- **Issue :** à créer
- **Mis à jour le :** 2026-12-27
- **Références :** `EX-04` ([PRD](../prd/produit.md)), [ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md)
- **Dépend de :** [Consulter les résumés par semaine, mois et année](consulter-resumes.md), [Donner un style cohérent à toutes les pages](style-interface.md), [Consulter les valeurs jour par jour, une année à la fois](consulter-jours.md)

## User story

En tant que personne qui suit ses données, je veux repérer la ligne et la colonne de la case que je pointe, afin de savoir sans erreur à quelle période et à quelle mesure correspond un résultat.

## Contexte

Le tableau des résumés peut avoir une cinquantaine de colonnes et plus de cent lignes. Aujourd'hui, la ligne sous la souris change de fond, mais rien n'indique la colonne. Ce fond masquerait aussi la couleur des cases, si elles en reçoivent une plus tard.

## Comportement attendu

1. Dans le tableau de la page « Résumés », quand la souris est sur un résultat, un contour entoure toute sa ligne, nom de la période compris, et un autre toute sa colonne, titre du résumé compris.
2. Le fond des cases ne change plus au survol : seul le contour signale la ligne et la colonne.
3. Le contour suit la souris d'une case à l'autre, et disparaît quand elle quitte le tableau.
4. Afficher le contour ne déplace et ne redimensionne aucune case.

### Cas limites et erreurs

- Si la souris est sur le nom d'une période, alors seule sa ligne est entourée.
- Si la souris est sur le titre d'un résumé, alors seule sa colonne est entourée.
- Si la souris est sur le titre d'un groupe ou d'une mesure, qui peut couvrir plusieurs colonnes, alors rien n'est entouré.
- Si la vue est « Jours », où les colonnes n'ont pas de titre de résumé, alors le titre de la mesure en tient lieu.
- Si le tableau a défilé, alors le contour reste visible sur le nom de la période et sur le titre du résumé, qui restent fixes, et ne passe pas par-dessus eux ailleurs.
- Si le tableau défile sans que la souris bouge, alors le contour passe à la case qui se trouve sous elle.

## Hors périmètre

- Colorer les cases selon leur valeur : ce besoin aura sa propre spec.
- Les tableaux des autres pages, qui n'ont pas de surlignage aujourd'hui.
- Garder une ligne ou une colonne entourée après un clic, et se déplacer de case en case au clavier.

## Critères d'acceptation

- [x] **CA-1 :** Quand la souris est sur un résultat, alors sa ligne et sa colonne sont entourées, du nom de la période au dernier résultat et du titre du résumé à la dernière période, et aucune autre ne l'est.
- [x] **CA-2 :** Quand la souris est sur le nom d'une période, le titre d'un résumé, ou le titre d'un groupe ou d'une mesure, alors sont entourées respectivement la ligne seule, la colonne seule, ou aucune des deux.
- [x] **CA-3 :** Quand la souris parcourt le tableau, alors le fond d'aucune case ne change, et aucune case ne bouge ni ne change de taille.
- [x] **CA-4 :** Quand la souris quitte le tableau, alors il n'y a plus de contour.
- [x] **CA-5 :** Quand le contour est affiché, alors son contraste avec les fonds du tableau et avec les quatre teintes pâles de la spec du style est d'au moins 3:1, et il se distingue des filets du tableau.
- [x] **CA-6 :** Quand le tableau a défilé dans les deux sens, alors le contour est visible sur les titres et les périodes fixes, et ne recouvre pas les autres.
- [x] **CA-7 :** Quand la base contient trois ans de journées et 50 mesures à trois résumés, alors le contour suit la souris en moins de 100 ms, et la page des semaines respecte toujours le `CA-14` de [sa spec](consulter-resumes.md).

## Repères techniques

La page des semaines était proche de sa limite de 2 secondes dans le cas le plus lourd, avant de se limiter à une année (`CA-16` de [Colorer les valeurs hautes et basses](colorer-valeurs.md)) : le contour ne doit pas alourdir chaque case. Le rendu s'essaie à la main, car `CLAUDE.md` exclut les tests dans un navigateur.
