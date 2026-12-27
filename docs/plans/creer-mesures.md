# Plan : Créer ses groupes et ses mesures

- **Origine :** [Créer ses groupes et ses mesures](../specs/creer-mesures.md)
- **Statut :** Terminé
- **Mis à jour le :** 2026-12-27

## Approche

Trois parties séparées : les requêtes SQL, réunies dans un même module ([ADR-0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md)), le contrôle des formulaires, fait de fonctions pures côté serveur ([ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md)), et les pages, qui les relient. L'affichage vient d'abord, puis le refus des requêtes d'un autre site ([ADR-0001](../adr/0001-proposer-une-interface-web-locale.md), [ADR-0003](../adr/0003-servir-l-interface-avec-flask.md)), avant tout formulaire qui enregistre. Aucune dépendance nouvelle, aucune migration, et aucun JavaScript : une règle CSS masque l'unité et les décimales pour un texte.

## Étapes

- [x] **1. Chaque connexion à la base contrôle les clés étrangères, et une création interrompue n'est plus prise pour une vraie base**
  - Modifications : `vidimost/database.py` (ouverture d'une connexion avec les clés étrangères, [ADR-0004](../adr/0004-stocker-les-donnees-dans-sqlite.md) ; marque de Vidimost écrite dans la même transaction que les tables), `tests/test_database.py`
  - Vérification : tests : une mesure rattachée à un groupe absent est refusée ; une création interrompue avant la fin ne laisse pas la marque de Vidimost dans le fichier
  - Critères : préparation indispensable à `CA-5` ; règle deux remarques de `docs/differe.md`
- [x] **2. La page « Mesures » affiche ce que contient la base, et l'accueil y mène**
  - Modifications : `vidimost/repository.py` (lecture des groupes et des mesures), `vidimost/web.py`, `vidimost/cli.py` (la page reçoit le fichier de données), `vidimost/templates/`, tests associés
  - Vérification : tests sur une base remplie en SQL : ordre, réglages affichés, groupe vide présent, nom contenant du HTML, accueil avec et sans mesure
  - Critères : `CA-9`, `CA-10`
- [x] **3. Une demande d'enregistrement venue d'un autre site est refusée**
  - Modifications : `vidimost/web.py`, `tests/test_web.py`
  - Vérification : tests : origine étrangère, absente, ou autre port de la même machine refusées ; origine de Vidimost acceptée, par `127.0.0.1` comme par `localhost`
  - Critères : `CA-8`
- [x] **4. Un formulaire crée un groupe**
  - Modifications : `vidimost/forms.py` (contrôle du nom), `vidimost/repository.py`, `vidimost/web.py`, page « Mesures », tests associés
  - Vérification : tests : ajout en dernier, espaces retirés, nom vide, trop long ou déjà pris refusé avec son message, saisie conservée, base inchangée après un refus, rechargement sans second ajout
  - Critères : `CA-3`, `CA-5`, `CA-7` (invitation), pour les groupes
- [x] **5. Un formulaire crée une mesure**
  - Modifications : `vidimost/forms.py` (type, unité, décimales), `vidimost/repository.py`, `vidimost/web.py`, page « Mesures », feuille de style, tests associés
  - Vérification : tests : nombre et texte, décimales de 0 à 10, même nom dans deux groupes, chaque refus de la spec, formulaire absent sans groupe
  - Critères : `CA-1`, `CA-2`, `CA-3`, `CA-5`, `CA-6`, `CA-7`
- [x] **6. Le parcours complet est essayé et le `README.md` est à jour**
  - Modifications : `README.md` (ce que Vidimost sait faire aujourd'hui)
  - Vérification : essai réel avec `VIDIMOST_DB`, sans toucher à `data/` : créer, être refusé, redémarrer, retrouver ses mesures dans le même ordre ; envoi depuis un autre site
  - Critères : `CA-4`, et contrôle d'ensemble de `CA-1` à `CA-10`

## Décisions et écarts

- Faut-il traiter ici la création de base coupée net, notée dans `docs/differe.md` ? : oui, à l'étape 1, car une base sans tables ferait planter la page. Un fichier inachevé est désormais refusé au démarrage.
