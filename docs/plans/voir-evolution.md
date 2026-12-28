# Plan : Voir l'évolution d'une mesure

- **Origine :** [Voir l'évolution d'une mesure](../specs/voir-evolution.md)
- **Statut :** Terminé
- **Mis à jour le :** 2026-12-28

## Approche

Le serveur calcule la courbe et la page l'affiche en SVG, sans bibliothèque ([ADR-0008](../adr/0008-dessiner-les-graphiques-en-svg-cote-serveur.md)). Les valeurs viennent des requêtes existantes : celle des valeurs d'une mesure pour les jours, celle du tableau des résumés pour les périodes, ce qui garantit les mêmes résultats. Le calcul des positions et des graduations est séparé des pages et de la base, pour être testé sans navigateur. Les choix sont dans l'adresse de la page, par un formulaire en lecture seule ; un petit script ne sert qu'à lire les points ([ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md)). Ni migration ni dépendance.

## Étapes

- [x] **1. Les valeurs à dessiner sont prêtes, absences comprises**
  - Modifications : nouveau fichier pour la suite des valeurs d'une mesure, tests associés
  - Vérification : tests : jours et périodes consécutifs entre deux dates, absence distincte de zéro, période partiellement choisie gardée avec son résumé entier, période incomplète, valeur affichée comme dans le tableau des résumés, semaines à cheval sur deux années
  - Critères : préparation de `CA-2`, `CA-3`, `CA-6` et `CA-9`
- [x] **2. Les positions et les graduations du graphique sont calculées**
  - Modifications : nouveau fichier pour la géométrie du graphique, tests associés
  - Vérification : tests : écarts proportionnels aux dates, morceaux de courbe séparés par une absence, valeur isolée, graduations rondes de quelques décimales à des milliers, valeurs négatives, valeurs toutes égales ou valeur unique, dates graduées de quelques jours à plusieurs années, 1 200 à 1 230 sur l'essentiel de la hauteur
  - Critères : préparation de `CA-2`, `CA-6` et `CA-7`
- [x] **3. La page « Évolution » montre une mesure par jour, sur un an**
  - Modifications : `vidimost/web.py`, nouvelle page, menu, `vidimost/static/style.css`, tests associés
  - Vérification : tests : cinq entrées du menu dans l'ordre, liste des mesures par groupe, non suivie présente et texte absent, un point par valeur, unité, première mesure à l'ouverture, aucune mesure de type nombre, aucun résultat ; essai dans Chromium avec une capture
  - Critères : `CA-1`, `CA-2`, `CA-6`, `CA-7`
- [x] **4. On choisit les jours, les semaines, les mois ou les années, et le résumé**
  - Modifications : `vidimost/web.py`, page « Évolution », tests associés
  - Vérification : tests : points égaux aux cases du tableau des résumés, y compris pour un résumé non choisi, résumé proposé d'abord, moyenne pondérée seulement avec un poids, repli si le résumé n'existe pas, forme différente d'une période incomplète
  - Critères : `CA-3`, `CA-4`, `CA-9`
- [x] **5. On choisit la période affichée**
  - Modifications : lecture et contrôle des choix, page « Évolution », tests associés
  - Vérification : tests : raccourcis « 3 mois », « 1 an » et « Tout », dates libres, autres choix gardés, date invalide, début après la fin, choix toujours affichés après un refus
  - Critères : `CA-5`, `CA-10`
- [x] **6. On lit la date et la valeur exacte de chaque point**
  - Modifications : nouveau script, page « Évolution », `vidimost/static/style.css`, tests associés
  - Vérification : tests : libellé de chaque point, mention « incomplète », script servi ; essai dans Chromium : survol, flèches gauche et droite, focus visible, texte annoncé dans l'arbre d'accessibilité
  - Critères : `CA-8`, fin de `CA-9`
- [x] **7. Le parcours complet est essayé et le `README.md` est à jour**
  - Modifications : `README.md`, défauts trouvés
  - Vérification : essai dans Chromium avec le vrai serveur et une base jetable de trois ans de journées et 50 mesures, sans toucher à `data/` : temps d'affichage de chaque sorte de graphique, contrastes, clavier, aucun autre site contacté
  - Critères : `CA-11`, contrôle d'ensemble de `CA-1` à `CA-10`

## Décisions et écarts

- « Tout » commence à la première journée enregistrée, et non à la première valeur de la mesure : changer de mesure garde ainsi la même période.
- « 3 mois » et « 1 an » commencent au même jour du mois, trois mois ou un an plus tôt.
- Une semaine, un mois ou une année est placé à son premier jour. L'axe commence donc un peu avant la date de début quand elle tombe au milieu d'une période.
- Unité de temps à l'ouverture de la page : par mois, et non par jour, sur demande du développeur le 2026-12-28. La spec est mise à jour.
- L'axe des dates ne va pas avant la première journée enregistrée, ni après aujourd'hui, même si la période choisie est plus longue : une date très éloignée donnerait sinon des centaines de milliers de jours vides à calculer.
- `CA-8` est accepté sans essai avec un lecteur d'écran (développeur, 2026-12-28) : la date et la valeur du point sont fournies par `aria-valuetext` et suivent chaque déplacement. La limite est notée dans `docs/differe.md`.
