# Plan : Lancer Vidimost et l'ouvrir dans le navigateur

- **Origine :** [Lancer Vidimost et l'ouvrir dans le navigateur](../specs/socle.md)
- **Statut :** Terminé
- **Mis à jour le :** 2026-12-27

## Approche

Un paquet Python `vidimost/`, à la racine du dépôt, sépare la page (Flask), le serveur (Gunicorn), l'accès aux données (`sqlite3`) et le démarrage, qui les relie et transforme les erreurs en messages. Le démarrage ouvre le port, puis contrôle ou crée la base, et ne sert la page qu'ensuite : un port déjà pris ne laisse donc aucun fichier derrière lui.

ADR appliqués : [0001](../adr/0001-proposer-une-interface-web-locale.md) (écoute locale), [0003](../adr/0003-servir-l-interface-avec-flask.md) (Flask et Gunicorn), [0004](../adr/0004-stocker-les-donnees-dans-sqlite.md) et [0007](../adr/0007-garder-les-donnees-dans-data.md) (fichier de données), [0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md) (HTML sans ressource externe), [0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md) (migrations).

## Étapes

- [x] **1. La page d'accueil existe et refuse les noms d'hôte étrangers**
  - Modifications : `pyproject.toml` et `uv.lock` (dépendances Flask et Gunicorn, dossier contrôlé par `basedpyright`), `vidimost/web.py`, `vidimost/templates/home.html`, `tests/test_web.py`
  - Vérification : tests de la page avec le client de test de Flask : textes affichés, hôtes acceptés et refusés, aucune adresse externe dans le HTML
  - Critères : `CA-5` (nom d'hôte), `CA-6`
- [x] **2. `uv run vidimost` sert la page sur la machine seule**
  - Modifications : `pyproject.toml` (paquet installable et commande `vidimost`), `vidimost/server.py`, `vidimost/cli.py`, tests associés
  - Vérification : test du port déjà pris ; essai réel de la commande : adresse affichée, page servie, refus depuis l'adresse réseau de la machine, arrêt par `Ctrl+C`, code d'erreur si le port est pris
  - Critères : `CA-1`, `CA-5` (réseau), `CA-7` (port)
- [x] **3. Le fichier de données est créé au premier démarrage, puis réutilisé**
  - Modifications : `vidimost/database.py`, `vidimost/migrations/0001_initial.sql`, `vidimost/cli.py` (choix du fichier avec `VIDIMOST_DB`), `tests/test_database.py`
  - Vérification : tests : mêmes tables que `docs/datamodel/schema.sql`, droits `0600`, données intactes à la réouverture, choix du fichier ; essai réel avec `VIDIMOST_DB`, sans toucher à `data/`
  - Critères : `CA-2`, `CA-3`, `CA-4`
- [x] **4. Un fichier de données inutilisable empêche le démarrage**
  - Modifications : `vidimost/database.py`, `vidimost/cli.py`, tests associés
  - Vérification : un test par cas (dossier absent, dossier ou fichier non modifiable, fichier quelconque, base SQLite étrangère, version plus récente), qui contrôle le message et compare le contenu du fichier avant et après ; essai réel du code d'erreur
  - Critères : `CA-7`
- [x] **5. Le `README.md` explique comment installer, lancer et vérifier le projet**
  - Modifications : `README.md`
  - Vérification : suivre le `README.md` sur une copie neuve du dépôt, dans un dossier temporaire, puis lancer toutes les commandes de vérification
  - Critères : `CA-1`, `CA-8`

## Décisions et écarts

- Que faire si `VIDIMOST_DB` désigne un fichier dans un dossier qui n'existe pas ? : refuser de démarrer en nommant le dossier. Une faute de frappe créerait sinon une base vide ailleurs. Seul `data/` est créé automatiquement. La spec est complétée.
- Contrôles faits à la main par le développeur le 2026-12-27 : page ouverte dans un navigateur (`CA-1`), aucun autre serveur contacté (`CA-6`), aucune réponse depuis un autre appareil du réseau (`CA-5`).
