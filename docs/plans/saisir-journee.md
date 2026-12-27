# Plan : Saisir et corriger une journée

- **Origine :** [Saisir et corriger une journée](../specs/saisir-journee.md)
- **Statut :** Terminé
- **Mis à jour le :** 2026-12-27

## Approche

Même séparation que pour les mesures : les requêtes dans `vidimost/repository.py` ([ADR-0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md)), le contrôle des valeurs en fonctions pures dans `vidimost/forms.py`, et la page qui les relie. Chaque journée a sa propre adresse, qui sert à l'afficher et à l'enregistrer : la journée affichée est donc toujours celle qui est enregistrée. Le JavaScript, sans dépendance, n'ajoute que le clavier et la confirmation de sortie ([ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md)). Aucune migration.

## Étapes

- [x] **1. La page « Journée » affiche une journée et mène aux autres**
  - Modifications : `vidimost/repository.py` (lecture des mesures suivies et d'une journée), `vidimost/web.py`, page « Journée », lien sur l'accueil, tests associés
  - Vérification : tests sur une base remplie en SQL : ordre des groupes et des mesures, unité, valeurs déjà enregistrées, mesure sans valeur, nombre affiché avec une virgule, jour précédent et suivant, date future ou impossible refusée, aucune mesure suivie
  - Critères : `CA-1`, `CA-8` (affichage), `CA-11` (affichage), `CA-13`
- [x] **2. Une journée est contrôlée, puis enregistrée en entier ou pas du tout**
  - Modifications : `vidimost/forms.py` (lecture des nombres, des textes et du commentaire), `vidimost/repository.py` (enregistrement d'une journée), tests associés
  - Vérification : tests des nombres acceptés et refusés ; tests SQL : ajout, correction, valeur effacée, zéro distinct de l'absence, journée vidée supprimée, valeur d'une mesure hors formulaire conservée, rien d'enregistré après une erreur
  - Critères : préparation de `CA-2` à `CA-7` et de `CA-12`
- [x] **3. Le bouton « Enregistrer » enregistre la journée affichée**
  - Modifications : `vidimost/web.py`, page « Journée », tests associés
  - Vérification : tests : journée incomplète puis complétée, confirmation, rechargement sans second envoi, refus avec toute la saisie et un message par mesure, base inchangée après un refus, date future, minuit passé pendant la saisie, envoi d'un autre site
  - Critères : `CA-2` à `CA-8`, `CA-11`, `CA-12`, `CA-14`
- [x] **4. La saisie se fait au clavier et prévient avant de perdre des changements**
  - Modifications : un fichier JavaScript dans `vidimost/static/`, page « Journée »
  - Vérification : essai jetable dans Chromium, hors du dépôt : `Entrée`, `Tab`, `Ctrl+Entrée`, retour à la ligne dans le commentaire, confirmation avec changements ou après un refus, aucune sans changement ni à l'enregistrement
  - Critères : `CA-9`, `CA-10`
- [x] **5. Le parcours complet est essayé et le `README.md` est à jour**
  - Modifications : `README.md`
  - Vérification : essai réel sur un autre port et avec une base jetable de 50 mesures fictives, sans toucher à `data/`
  - Critères : contrôle d'ensemble de `CA-1` à `CA-14`

## Décisions et écarts

- Que faire d'un nombre trop long pour être gardé exactement par SQLite ? : le refuser au-delà de 15 chiffres, avec un message, plutôt que de l'arrondir en silence. La spec est complétée.
- Faut-il chronométrer la saisie, comme le suggère l'objectif du PRD ? : non, le temps de saisie n'a pas d'importance pour le développeur. L'essai chronométré est retiré du plan, la durée de la spec, et l'objectif du PRD avec le risque et le hors périmètre qui s'y rapportaient.
