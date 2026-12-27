# ADR-0006 : Accéder aux données en SQL direct

Statut : accepté · 2026-12-27

## Contexte

Les données sont dans un fichier SQLite ([ADR-0004](0004-stocker-les-donnees-dans-sqlite.md)), lu et modifié par un programme Python ([ADR-0002](0002-developper-en-python.md)). Il faut choisir comment ce programme écrit ses requêtes, et comment les tables évoluent sans perdre les données déjà saisies.

Le [modèle conceptuel](../datamodel/mcd.md) compte cinq entités et cinq associations. Les résumés sont des moyennes, minimums, maximums et moyennes pondérées par période, recalculés à la demande.

## Options étudiées

### SQL direct

Le module `sqlite3`, fourni avec Python, et des migrations dans des fichiers `.sql` numérotés. Rien à installer, et un schéma lisible tel quel. Le code qui applique les migrations et transforme les lignes en objets est à écrire.

### SQLAlchemy et Alembic

Les tables sont décrites en Python, et une partie des migrations est générée. C'est plus confortable si le modèle change souvent. Il y a en échange deux outils à maîtriser et à tenir à jour, et les requêtes de calcul demandent quand même de penser en SQL.

## Décision

Le programme utilise le module `sqlite3` et des requêtes SQL écrites à la main. Avec quelques tables et des calculs qui s'expriment naturellement en SQL, un ORM ajouterait plus d'apprentissage qu'il n'épargnerait de code.

## Conséquences

- Le projet n'a aucune dépendance pour l'accès aux données.
- Les requêtes sont regroupées dans une même partie du code, et non dispersées dans les pages.
- Les valeurs passent toujours par des [paramètres](https://docs.python.org/3/library/sqlite3.html), jamais par du texte assemblé, pour éviter les injections SQL.
- Les migrations sont appliquées dans l'ordre. SQLite retient le numéro de la dernière dans [`user_version`](https://www.sqlite.org/pragma.html#pragma_user_version).
- Chaque migration s'exécute dans une transaction explicite. Sans elle, un script interrompu par une erreur laisse des tables à moitié modifiées. Une sauvegarde est faite avant toute migration d'une base qui contient des données.
- Le schéma existe à deux endroits : `docs/datamodel/schema.sql`, qui décrit l'état voulu, et les migrations, qui y mènent. Un test vérifie que les deux donnent les mêmes tables.
- Rien ne signale une erreur dans une requête avant son exécution : chaque requête doit être couverte par un test.

## À réexaminer si

- Les migrations deviennent assez fréquentes ou délicates pour que leur écriture à la main soit une source d'erreurs.
- Le projet passe à un autre moteur de base de données.
