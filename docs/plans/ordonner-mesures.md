# Plan : Ordonner ses mesures et ses groupes

- **Origine :** [Ordonner ses mesures et ses groupes](../specs/ordonner-mesures.md)
- **Statut :** Terminé
- **Mis à jour le :** 2026-12-29

## Approche

Un navigateur envoie les champs d'un formulaire dans l'ordre où ils sont affichés. L'ordre des lignes de « Modifier les mesures » suffit donc à transmettre l'ordre choisi, sans champ supplémentaire, et la confirmation de sortie, qui compare la saisie à celle de départ, le prend déjà en compte. Un petit script déplace les lignes ; le serveur ne retient que les groupes et les mesures qu'il connaît, puis renumérote leurs places.

ADR appliqués : [0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md) (peu de JavaScript, contrôle côté serveur), [0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md) (requêtes réunies et testées).

## Étapes

- [x] **1. L'ordre reçu est lu, et gardé après un refus**
  - Modifications : `vidimost/forms.py`, `vidimost/web.py` (affichage de « Modifier les mesures »), `tests/test_forms.py`, `tests/test_web.py`
  - Vérification : tests : groupes et mesures rendus dans l'ordre reçu, élément inconnu ignoré, élément absent de l'envoi affiché à la fin, page refusée dans l'ordre choisi avec toute la saisie, rien d'enregistré
  - Critères : `CA-6`
- [x] **2. L'enregistrement suit l'ordre reçu**
  - Modifications : `vidimost/repository.py`, `tests/test_repository.py`, `tests/test_web.py`
  - Vérification : tests SQL en mémoire : groupes et mesures réordonnés, places égales ou avec des trous, élément absent de l'envoi placé à la fin, une ou plusieurs mesures déplacées dans un autre groupe, valeurs et autres réglages inchangés, rien d'enregistré après une erreur ; tests des pages : toutes suivent le nouvel ordre, et renvoyer la page sans la changer ne change rien
  - Critères : `CA-2`, `CA-3`, `CA-5`, `CA-7`, `CA-8`
- [x] **3. Les boutons déplacent les lignes à l'écran**
  - Modifications : `vidimost/templates/measure_settings.html`, `vidimost/static/measure_order.js` (nouveau), `vidimost/static/style.css`, `tests/test_web.py`
  - Vérification : tests : deux boutons par groupe et par mesure, nom annoncé de chacun, script chargé ; essai dans Chromium : déplacement d'une mesure et d'un groupe, boutons inactifs aux deux bouts, saisie en cours gardée, plusieurs appuis de suite à la souris et au clavier, place annoncée, confirmation de sortie, fenêtre étroite
  - Critères : `CA-1`, `CA-4`, `CA-5`, `CA-9`, `CA-10`, `CA-11`
- [x] **4. Le `README.md` explique l'ordre, et le tout est essayé dans les deux navigateurs**
  - Modifications : `README.md`, `docs/differe.md`
  - Vérification : essai complet dans Chromium et Firefox sur une base fictive de 50 mesures : déplacements, enregistrement, redémarrage, ordre des autres pages, refus, mesure créée entre-temps, « Page précédente », clavier seul
  - Critères : `CA-2`, `CA-3`, `CA-9`, `CA-10`, `CA-11`

## Décisions et écarts

- Les boutons portent-ils le mot « Monter » ou une flèche ? Une flèche, `↑` ou `↓`, avec « Monter » ou « Descendre » au survol et pour un lecteur d'écran : en toutes lettres, le tableau dépasserait d'une fenêtre de 1 280 px.
- Faut-il essayer `CA-11` avec un vrai lecteur d'écran ? Non, le développeur accepte le contrôle du nom des boutons et du texte annoncé. L'essai reste noté dans `docs/differe.md`.
