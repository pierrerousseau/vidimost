# Plan : Choisir les résumés d'une mesure

- **Origine :** [Choisir les résumés d'une mesure](../specs/choisir-resumes.md)
- **Statut :** Terminé
- **Mis à jour le :** 2026-12-27

## Approche

Même séparation que pour la journée : les requêtes dans `vidimost/repository.py` ([ADR-0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md)), le contrôle des choix en fonctions pures dans `vidimost/forms.py`, et la page qui les relie. Le poids choisi détermine à lui seul la moyenne pondérée : le programme écrit les deux ensemble, donc l'un ne peut pas exister sans l'autre. Le JavaScript, sans dépendance, n'ajoute que les boutons de colonne et la confirmation de sortie ([ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md)). Aucune migration.

## Étapes

- [x] **1. La page « Choix des résumés » affiche les choix enregistrés**
  - Modifications : `vidimost/repository.py` (lecture des résumés et des poids), `vidimost/display.py` (noms des résumés), `vidimost/web.py`, nouvelle page, lien sur la page « Mesures », tests associés
  - Vérification : tests sur une base remplie en SQL : ordre des groupes et des mesures, cases et poids déjà enregistrés, mesure de type texte absente, mesure non suivie présente, poids nommés « groupe – mesure » sans la mesure elle-même, nom contenant du HTML, libellé de chaque case et de chaque liste, aucune mesure de type nombre
  - Critères : `CA-1`, `CA-5`, `CA-9`, `CA-11` (libellés)
- [x] **2. Les choix sont contrôlés, puis enregistrés en entier ou pas du tout**
  - Modifications : `vidimost/forms.py` (lecture et contrôle des choix), `vidimost/repository.py` (enregistrement), tests associés
  - Vérification : tests des poids refusés : inexistant, de type texte, mesure elle-même ; tests SQL sur une base en mémoire : ajout, retrait, poids et moyenne pondérée ajoutés et retirés ensemble, poids réciproques, valeurs quotidiennes inchangées, choix d'une mesure hors formulaire conservés, rien d'enregistré après une erreur
  - Critères : préparation de `CA-2` à `CA-4`, de `CA-7` et de `CA-8`
- [x] **3. Le bouton « Enregistrer » enregistre tout le tableau**
  - Modifications : `vidimost/web.py`, page « Choix des résumés », tests associés
  - Vérification : tests : plusieurs mesures en un envoi, confirmation, rechargement sans second envoi, refus avec tous les choix conservés et un message qui nomme la mesure, base inchangée après un refus, mesure créée pendant que la page est ouverte, envoi d'un autre site
  - Critères : `CA-2`, `CA-3`, `CA-4`, `CA-7`, `CA-8`, `CA-12`
- [x] **4. Une colonne se coche d'un coup, et la page prévient avant de perdre des choix**
  - Modifications : un fichier JavaScript dans `vidimost/static/`, page « Choix des résumés », test associé
  - Vérification : essai jetable dans Chromium, hors du dépôt : bouton de chaque colonne, autres colonnes inchangées, usage au clavier, confirmation avec changements ou après un refus, aucune sans changement ni à l'enregistrement
  - Critères : `CA-6`, `CA-10`, `CA-11` (clavier)
- [x] **5. Le parcours complet est essayé et le `README.md` est à jour**
  - Modifications : `README.md`
  - Vérification : essai réel sur un autre port et avec une base jetable de 50 mesures fictives, redémarrage compris, sans toucher à `data/`
  - Critères : contrôle d'ensemble de `CA-1` à `CA-12`

## Décisions et écarts

- Faut-il essayer un vrai lecteur d'écran pour `CA-11` ? : non, le développeur accepte le contrôle des libellés dans la page et l'essai au clavier dans Chromium.
