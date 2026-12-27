# ADR-0004 : Stocker les données dans SQLite

Statut : accepté · 2026-12-27 · emplacement du fichier modifié par l'[ADR-0007](0007-garder-les-donnees-dans-data.md)

## Contexte

Vidimost conserve des données quotidiennes sur la machine d'une seule personne ([PRD](../prd/produit.md)). Le volume est faible : une cinquantaine de valeurs par jour, soit moins de 20 000 par an, et environ trois ans d'historique à reprendre (EX-07).

Un même programme lit et écrit ces données ([ADR-0002](0002-developper-en-python.md), [ADR-0003](0003-servir-l-interface-avec-flask.md)). Une partie d'entre elles peut concerner la santé, et le dépôt du projet est public.

## Options étudiées

### SQLite

Une base SQL complète dans un seul fichier, sans serveur à installer. Le module `sqlite3` est fourni avec Python. Les écritures se font l'une après l'autre et les types sont peu stricts par défaut.

### PostgreSQL

Des types plus stricts, davantage de fonctions de calcul et de nombreux accès simultanés. Il faut en échange installer, démarrer, mettre à jour et sauvegarder un serveur, pour un usage qui ne compte qu'une personne sur une machine.

## Décision

Les données sont stockées dans un fichier SQLite. Pour une seule personne et ce volume, les atouts de PostgreSQL ne serviraient pas, alors que son entretien serait bien réel.

## Conséquences

- Il n'y a aucun serveur de base à administrer, et les tests peuvent créer une base jetable en un instant.
- Le fichier de données reste hors du dossier du dépôt, pour qu'il ne puisse pas être publié par erreur. Son emplacement sera fixé dans une spec.
- Sans précaution, SQLite accepte du texte dans une colonne numérique : `12;5` y serait enregistré tel quel, l'erreur même que le PRD reproche au tableur. Les tables sont donc créées en mode [`STRICT`](https://www.sqlite.org/stricttables.html), qui demande SQLite 3.37 ou plus. La machine actuelle a la version 3.45.
- Les clés étrangères [ne sont pas contrôlées par défaut](https://www.sqlite.org/foreignkeys.html). Il faut les activer à chaque connexion.
- Copier le fichier pendant une écriture peut donner [une copie corrompue](https://www.sqlite.org/howtocorrupt.html). Une sauvegarde passe par la fonction de sauvegarde de SQLite, ou se fait programme arrêté.
- Le fichier n'est pas chiffré : la confidentialité repose sur les droits d'accès et le chiffrement du disque de la machine.
- Modifier une table existante est [plus limité](https://www.sqlite.org/lang_altertable.html) qu'avec PostgreSQL. L'outil d'accès aux données et la façon de faire évoluer le schéma restent à choisir.

## À réexaminer si

- Plusieurs machines ou plusieurs personnes doivent écrire dans la même base.
- Le produit est hébergé sur un service qui ne conserve pas les fichiers locaux.
