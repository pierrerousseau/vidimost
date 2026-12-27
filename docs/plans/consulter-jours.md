# Plan : Consulter les valeurs jour par jour, une année à la fois

- **Origine :** [Consulter les valeurs jour par jour, une année à la fois](../specs/consulter-jours.md)
- **Statut :** Terminé
- **Mis à jour le :** 2026-12-27

## Approche

La vue « Jours » a sa propre page, car ses colonnes diffèrent de celles des résumés : une par mesure, sans titre de résumé. Elle reprend le style du tableau des résumés, dont les titres restent déjà visibles au défilement, et partage avec lui les liens entre les vues. Une seule requête SQL lit les valeurs de l'année affichée ([ADR-0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md)). La page est en HTML, sans JavaScript ([ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md)). Ni migration ni dépendance.

## Étapes

- [x] **1. La base donne les valeurs d'une année, jour par jour**
  - Modifications : `vidimost/repository.py`, tests associés
  - Vérification : tests SQL sur une base en mémoire : du 30 décembre 2024 au 5 janvier 2025, journées réparties entre les deux années, ordre des jours, zéro distinct d'une absence, journée avec un commentaire seul présente et sans valeur, texte absent, mesure non suivie présente
  - Critères : préparation de `CA-2` à `CA-5`
- [x] **2. La vue « Jours » affiche l'année la plus récente**
  - Modifications : `vidimost/web.py`, `vidimost/summary_table.py`, nouvelle page, liens entre les vues, tests associés
  - Vérification : tests : « Résumés » ouvert sur les semaines, lien « Jours » en premier et mis en évidence, ordre des lignes et des colonnes, unités, `7,25`, `0` et `–` quel que soit le nombre de décimales, mesure sans résumé ou non suivie présente, texte absent, date qui mène à « Journée », correction visible à l'affichage suivant, titres associés aux cases
  - Critères : `CA-1`, `CA-4`, `CA-5`, `CA-6`, préparation de `CA-3` et `CA-7`
- [x] **3. On passe d'une année à l'autre, et la page dit ce qui manque**
  - Modifications : `vidimost/web.py`, page « Jours », tests associés
  - Vérification : tests : années proposées et année mise en évidence, journées de décembre et de janvier séparées, année sans journée, aucune journée, aucune mesure de type nombre, adresse qui n'est pas une année
  - Critères : `CA-2`, `CA-3`, `CA-8`
- [x] **4. Le parcours complet est essayé et le `README.md` est à jour**
  - Modifications : `README.md`, défauts trouvés
  - Vérification : essai dans Chromium avec le vrai serveur et une base jetable d'une année complète et 50 mesures, sans toucher à `data/` : temps d'affichage, titres et dates fixes à la souris et au clavier, arbre d'accessibilité, clic sur une date puis correction
  - Critères : `CA-7`, `CA-9`, contrôle d'ensemble de `CA-1` à `CA-8`

## Décisions et écarts

- Étape 2 : les colonnes et les lignes sont préparées dans un nouveau fichier, `vidimost/day_table.py`, et non dans `vidimost/summary_table.py`, car les deux tableaux n'ont ni les mêmes colonnes ni les mêmes données.
- Étape 4 : l'essai a montré qu'une date atteinte avec `Maj+Tab` pouvait se cacher sous les titres fixes. Une marge de défilement le corrige.
- Faut-il essayer un vrai lecteur d'écran pour `CA-7` ? : non, le développeur accepte le contrôle des titres dans l'arbre d'accessibilité de Chromium.
