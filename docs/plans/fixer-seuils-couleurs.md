# Plan : Fixer les seuils des couleurs

- **Origine :** [Fixer les seuils des couleurs](../specs/fixer-seuils-couleurs.md)
- **Statut :** Terminé
- **Mis à jour le :** 2026-12-28

## Approche

L'échelle d'une mesure se calcule déjà à un seul endroit, dans `vidimost/shades.py` : les nombres fixés y remplacent les nombres automatiques, et les quatre vues en profitent sans changer. La page « Choix des couleurs » reçoit ensuite les champs, puis les nombres automatiques. Calculer ces derniers pour 50 mesures et trois ans de journées prend environ 0,05 s sur une base fictive, donc rien n'est gardé en base.

ADR appliqués : [0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md) (HTML rendu par le serveur, peu de JavaScript), [0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md) (requêtes réunies et testées).

## Étapes

- [x] **1. L'échelle d'une mesure tient compte des nombres fixés**
  - Modifications : `vidimost/shades.py`, `tests/test_shades.py`
  - Vérification : tests avec les exemples de la spec : 6, 7 et 8 fixés, un seul nombre fixé, médiane hors des extrêmes, extrême ou milieu au-delà de toutes les valeurs, valeur égale à un extrême fixé, valeurs toutes égales ; échelles inchangées quand rien n'est fixé
  - Critères : `CA-2`, `CA-4`, `CA-5`
- [x] **2. Les quatre vues suivent les nombres enregistrés**
  - Modifications : `vidimost/repository.py` (lecture des trois colonnes), `vidimost/web.py`, tests associés
  - Vérification : tests sur des nombres écrits directement en base : même nuance pour un même nombre dans les quatre vues, valeur exceptionnelle ajoutée, progressions inchangées
  - Critères : `CA-2`, `CA-3`, `CA-9`
- [x] **3. La page « Choix des couleurs » enregistre les nombres**
  - Modifications : `vidimost/forms.py`, `vidimost/repository.py` (couleurs et nombres écrits ensemble), `vidimost/web.py`, `vidimost/templates/color_choices.html`, `vidimost/static/style.css`, tests associés
  - Vérification : tests : enregistrement et relecture sans arrondi, champ vidé, nombre mal écrit, trop long, mal ordonné ou égal, saisie gardée après un refus, nombre sans couleur, mesure créée entre-temps, autre site ; capture d'écran, y compris en fenêtre étroite
  - Critères : `CA-1`, `CA-7`, `CA-8`, `CA-11`
- [x] **4. Un champ vide montre le nombre automatique**
  - Modifications : `vidimost/repository.py` (nombres de toutes les mesures, même sans couleur), `vidimost/web.py`, `vidimost/templates/color_choices.html`, tests associés
  - Vérification : tests : nombre automatique seul ou à côté de nombres fixés, tiret sans valeur, nombre affiché égal à celui de l'échelle ; nom et description de chaque champ relevés dans Chromium ; temps d'affichage de la page
  - Critères : `CA-6`, `CA-10`, `CA-12`
- [x] **5. Le `README.md` explique les nombres, et le rendu est essayé**
  - Modifications : `README.md`, `docs/differe.md`
  - Vérification : essai complet dans Chromium et Firefox sur une base fictive : saisie, redémarrage, quatre vues, clavier, confirmation de sortie ; temps d'affichage des cinq pages sur trois ans et 50 mesures
  - Critères : `CA-1`, `CA-10`, `CA-11`, `CA-12`

## Décisions et écarts

- Où afficher « auto : 4,2 » ? En gris dans le champ vide. Le texte disparaît quand un nombre est tapé, revient quand le champ est vidé, et n'allonge pas la page. Une ligne sous chaque champ a été écartée.
- Que devient un nombre automatique situé du mauvais côté d'un nombre fixé ? Il prend la valeur de ce nombre. Avec des valeurs basses fixées à 100 et des valeurs de 80 au plus, le milieu et la valeur haute automatiques sont donc 100. C'est ce que demande `CA-5`, et la page montre ces nombres.
- Traiter la remarque de `docs/differe.md` sur le zéro devant la virgule, qui compte dans la limite de 15 chiffres ? Non, car la règle est partagée avec la page « Journée » et l'import.
- Annoncer le nombre automatique par le seul texte gris du champ ? Non : Chromium ne le met ni dans le nom ni dans la description du champ. Il est donc répété dans le nom annoncé (`CA-10`).
- Accepter `CA-10` sans essai avec un vrai lecteur d'écran ? Oui : le clavier et le nom de chaque champ ont été contrôlés dans Chromium et Firefox.
