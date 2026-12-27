# ADR-0007 : Garder les données dans data/, ignoré par git

Statut : accepté · 2026-12-27

## Contexte

L'[ADR-0004](0004-stocker-les-donnees-dans-sqlite.md) plaçait le fichier SQLite hors du dossier du dépôt, pour qu'il ne puisse pas être publié par erreur. Le dépôt est public et une partie des données peut concerner la santé. L'emplacement exact restait à fixer.

## Options étudiées

### `~/.local/share/vidimost/`

L'emplacement habituel sous Linux. Les données sont à l'abri de toute commande git, mais séparées du projet et moins visibles.

### `data/`, à la racine du projet

Tout est au même endroit, facile à trouver et à sauvegarder. La protection contre une publication repose sur `.gitignore`.

## Décision

Les données sont dans `data/vidimost.db`, et le dossier `data/` est ignoré par git. L'utilisateur préfère les garder avec le projet. Le reste de l'ADR-0004 ne change pas.

## Conséquences

- `git add .` et `git status` ignorent les données. Seul un `git add -f` pourrait les publier.
- `git clean -x` efface les fichiers ignorés, donc les données. Supprimer ou recloner le dossier du projet les perd aussi.
- Une sauvegarde doit donc se trouver ailleurs que dans le dossier du projet.
- Les tests et les essais n'utilisent jamais `data/`.

## À réexaminer si

- Le programme est installé autrement que depuis une copie du dépôt.
