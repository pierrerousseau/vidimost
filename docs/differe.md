# Remarques mises de côté

Petits défauts et améliorations repérés en chemin, à traiter plus tard. Rien ici n'est bloquant : un problème bloquant se corrige tout de suite.

Une remarque par ligne, ajoutée à la fin, au format ci-dessous. Une remarque traitée est retirée : git en garde la trace.

`- **<constat>** (<fichier ou document>) : <conséquence>. Piste : <action possible>. Source : <skill et slug>, <AAAA-MM-JJ>.`

## Remarques

- **Quatre connexions muettes retardent la page d'environ 5 s** (`vidimost/server.py`) : elles occupent les 4 fils d'exécution, puis le blocage se lève seul. Piste : augmenter `THREAD_COUNT` si cela se produit à l'usage. Source : check socle, 2026-12-27.
- **Une création de base coupée net peut laisser une base sans tables, acceptée ensuite** (`vidimost/database.py`) : `application_id` est écrit avant la transaction qui crée les tables. Piste : l'écrire dans la même transaction, ou refuser la version 0. Source : check socle, 2026-12-27.
- **Les clés étrangères ne sont pas activées** (`vidimost/database.py`) : sans effet tant qu'aucune donnée n'est écrite, mais l'ADR-0004 le demande à chaque connexion. Piste : le faire dans la spec « Créer ses groupes et ses mesures ». Source : check socle, 2026-12-27.
- **Un disque plein à la création de la base donne une erreur Python brute** (`vidimost/database.py`) : le démarrage échoue sans message en français. Piste : transformer l'erreur en `StartupError`. Source : implement socle, 2026-12-27.
- **Le nombre maximal de décimales n'est pas dans le modèle de données** (`docs/datamodel/dd.md`) : la spec fixe 10, le dictionnaire dit seulement « 0 ou plus ». Piste : l'ajouter avec `/datamodel dd`. Source : spec creer-mesures, 2026-12-27.
