# Plan : Consulter les résumés par semaine, mois et année

- **Origine :** [Consulter les résumés par semaine, mois et année](../specs/consulter-resumes.md)
- **Statut :** Terminé
- **Mis à jour le :** 2026-12-27

## Approche

Les calculs se font en SQL dans `vidimost/repository.py`, à chaque affichage et sans rien stocker ([ADR-0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md)) : la base rend des résultats non arrondis, que `vidimost/display.py` met ensuite en forme. Un premier essai du calcul, sur trois ans de journées et 50 mesures fictives, prend environ 0,2 seconde. La page est en HTML, et ses titres restent visibles grâce au CSS seul ([ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md)). Aucune migration ni dépendance.

## Étapes

- [x] **1. La base donne les périodes, avec la moyenne, le minimum et le maximum**
  - Modifications : `vidimost/repository.py`, tests associés
  - Vérification : tests SQL sur une base en mémoire : semaine, mois et année du 30 décembre 2024 au 5 janvier 2025, ordre des périodes, jour sans valeur ignoré, zéro compté, journée avec un commentaire seul, mesure de type texte absente, mesure non suivie présente
  - Critères : préparation de `CA-2` à `CA-4`
- [x] **2. La base donne aussi la moyenne pondérée et la progression**
  - Modifications : `vidimost/repository.py`, tests associés
  - Vérification : tests SQL sur une base en mémoire : 17,5 avec des poids de 1 et 3, valeur ou poids absent, somme des poids nulle, progression après plusieurs périodes vides, sans valeur antérieure ou sans valeur dans la période
  - Critères : préparation de `CA-5` à `CA-7`
- [x] **3. Les résultats et les périodes sont mis en forme**
  - Modifications : `vidimost/display.py`, tests associés
  - Vérification : tests : moitié arrondie en s'éloignant de zéro, imprécision des nombres décimaux sans effet, zéros de fin gardés, zéro sans signe, signe `+` d'une progression, nom des semaines, des mois et des années, dates d'une semaine à cheval sur deux années, période incomplète
  - Critères : `CA-8`, préparation de `CA-3`, `CA-6` et `CA-10`
- [x] **4. La page « Résumés » affiche le tableau**
  - Modifications : `vidimost/web.py`, nouvelle page, lien sur l'accueil, tests associés
  - Vérification : tests : passage entre semaines, mois et années, ordre des lignes et des colonnes, titres et unités, noms identiques dans deux groupes, tiret sans résultat, période incomplète, correction d'une journée et changement de réglage visibles dès l'affichage suivant, aucun résumé choisi, aucune journée, adresse d'une vue inconnue
  - Critères : `CA-1` à `CA-7`, `CA-9`, `CA-10`, `CA-11`, `CA-13`
- [x] **5. Les titres restent visibles quand le tableau défile**
  - Modifications : `vidimost/static/style.css`, page « Résumés », test associé
  - Vérification : essai jetable dans Chromium, hors du dépôt : défilement dans les deux sens, à la souris et au clavier, position des titres et des périodes, titres associés à une case dans l'arbre d'accessibilité
  - Critères : `CA-12`
- [x] **6. Le parcours complet est essayé et le `README.md` est à jour**
  - Modifications : `README.md`
  - Vérification : essai réel sur un autre port et avec une base jetable de trois ans de journées et 50 mesures à trois résumés, sans toucher à `data/` : temps d'affichage dans Chromium, et résultats comparés à un calcul indépendant en Python
  - Critères : `CA-14`, contrôle d'ensemble de `CA-1` à `CA-13`

## Décisions et écarts

- Faut-il essayer un vrai lecteur d'écran pour `CA-12` ? : non, le développeur accepte le contrôle des titres dans l'arbre d'accessibilité de Chromium.
- Faut-il une spec pour comparer les résumés avec ceux du tableur (`EX-07`) ? : non, le développeur a demandé une comparaison directe, faite une fois avec un script jetable le 2026-12-27. Sur les semaines, les mois et les années de trois ans d'historique, 8 865 résumés sur 8 910 sont identiques, au nombre de décimales du tableur. Les 45 autres viennent du tableur : plages de lignes fausses (12), tirets à la place d'un résultat (11), zéro affiché sans aucune valeur (8), mauvaise fonction (7), progressions mal calculées (4), moyennes annuelles à la place d'une progression (3). Tous les résumés de Vidimost sont égaux à un calcul exact fait à partir des mêmes valeurs.
- Faut-il corriger tout de suite les deux défauts d'imprécision trouvés par le contrôle, dont un sur `CA-7` ? : non, le développeur les a d'abord mis de côté, car ils ne touchent que des cas rares, et aucun résumé de l'historique actuel. Ils ont été corrigés ensuite, le 2026-12-27 : les moyennes et la progression se calculent en `Decimal`, dans des fonctions Python appelées par la requête SQL.
