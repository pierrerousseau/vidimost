# Plan : Modifier ses mesures et ses groupes

- **Origine :** [Modifier ses mesures et ses groupes](../specs/modifier-mesures.md)
- **Statut :** Terminé
- **Mis à jour le :** 2026-12-28

## Approche

La nouvelle page suit le modèle de « Choix des résumés » et de « Choix des couleurs » : un seul formulaire, contrôlé en entier, puis enregistré dans une seule transaction. Les contrôles d'une mesure sont ceux de sa création, réutilisés tels quels. La base refuse deux noms égaux à chaque instant : les éléments renommés reçoivent donc d'abord un nom provisoire qu'on ne peut pas taper, ce qui permet les échanges.

ADR appliqués : [0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md) (HTML rendu par le serveur, peu de JavaScript), [0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md) (requêtes réunies et testées).

## Étapes

- [x] **1. La base enregistre les réglages des mesures et les noms des groupes en une fois**
  - Modifications : `vidimost/repository.py` (lecture du suivi, enregistrement groupé), `tests/test_repository.py`
  - Vérification : tests SQL en mémoire : noms échangés entre deux mesures et entre deux groupes, nom libéré repris, une ou plusieurs mesures placées à la fin d'un autre groupe, ordre des autres inchangé, valeurs, résumés, poids, couleurs et seuils inchangés, éléments absents de l'envoi inchangés, rien d'enregistré après une erreur
  - Critères : `CA-3`, `CA-6`, `CA-7`
- [x] **2. Les réglages envoyés sont contrôlés**
  - Modifications : `vidimost/forms.py`, `tests/test_forms.py`
  - Vérification : tests : règles de la création appliquées à chaque ligne, noms en double entre groupes ou dans un groupe, y compris après un changement de groupe ou avec une mesure absente de l'envoi, échange accepté, type jamais modifiable, message qui nomme l'élément, le champ et la cause
  - Critères : `CA-7`, `CA-8`
- [x] **3. La page « Modifier les mesures » montre et enregistre les réglages**
  - Modifications : `vidimost/web.py`, `vidimost/templates/measure_settings.html` (nouveau), `vidimost/templates/measures.html` (lien), `vidimost/static/style.css`, tests associés
  - Vérification : tests : page complète, groupe vide, mesure de type texte, aucun groupe, enregistrement et confirmation, nouveaux réglages dans les autres pages, saisie gardée après un refus, mesure créée entre-temps, autre site ; décimales baissées puis rétablies ; captures d'écran, y compris en fenêtre étroite
  - Critères : `CA-1`, `CA-2`, `CA-3`, `CA-8`, `CA-9`, `CA-12`
- [x] **4. Cesser de suivre une mesure ne fait rien perdre**
  - Modifications : `vidimost/web.py` (page « Journée » ouverte avant l'arrêt du suivi), tests associés
  - Vérification : tests : mesure absente de « Journée » et présente dans les autres pages, valeurs intactes après l'enregistrement d'une journée, retour à sa place avec ses valeurs, moyenne pondérée par une mesure non suivie, plus aucune mesure suivie, valeur tapée juste avant l'arrêt du suivi enregistrée
  - Critères : `CA-4`, `CA-5`, `CA-10`
- [x] **5. Les pages et le `README.md` préviennent pour l'import, et le rendu est essayé**
  - Modifications : `vidimost/templates/measure_settings.html`, `vidimost/templates/import.html`, `README.md`, `docs/differe.md`, tests associés
  - Vérification : tests de l'avertissement ; essai complet dans Chromium et Firefox sur une base fictive de 50 mesures : saisie, redémarrage, clavier, nom annoncé de chaque champ, confirmation de sortie, « Page précédente »
  - Critères : `CA-2`, `CA-11`, `CA-12`, `CA-13`

## Décisions et écarts

- Que devient une valeur tapée dans une page « Journée » ouverte avant l'arrêt du suivi de sa mesure ? Elle est enregistrée, car elle a été tapée avant. Sans cela, elle serait ignorée sans message.
- Faut-il essayer la page avec un vrai lecteur d'écran pour `CA-13` ? Non : le contrôle au clavier et celui du nom donné à chaque champ suffisent.
