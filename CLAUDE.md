# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commits

Format : `:emoji: [scope] message`

- `:emoji:` : code emoji GitHub, écrit en toutes lettres (`:sparkles:`, `:bug:`, `:memo:`).
- `[scope]` : partie du projet concernée, entre crochets.
- `message` : en français, commence par un verbe conjugué à la troisième personne du singulier du présent (« ajoute », « corrige », et non « ajouter » ou « ajout de »).

Exemple : `:sparkles: [skills] ajoute la skill de génération de PRD`

Ne jamais exécuter `git push` : l'utilisateur pousse lui-même.

## Conventions de code

- **Langue** : tout est en anglais dans le code et la base (identifiants, fichiers, tables, colonnes, valeurs codées). Tout est en français dans la documentation, les commentaires et les docstrings, ainsi que dans les textes affichés à l'utilisateur. La correspondance avec le dictionnaire de données est dans `docs/datamodel/mpd.md`.
- **Environnement et dépendances** : `uv`.
- **Format et lint** : `ruff`.
- **Types** : toutes les fonctions sont annotées et vérifiées par `basedpyright`. `Any` est interdit. Les données structurées, comme les lignes lues en base, sont des `TypedDict`.

## Vérifications

À lancer avant de déclarer un travail fini ; toutes doivent passer :

```bash
uv run ruff format --check .
uv run ruff check .
uv run basedpyright
uv run pytest
uv run python tools/check_docs.py
```

La dernière contrôle que les états des specs, des plans et de l'index se tiennent. Un seul test : `uv run pytest tests/test_check_docs.py -k <nom>`.

Une erreur se corrige, elle ne se fait pas taire : pas de `noqa`, de `pyright: ignore` ni de règle désactivée sans l'accord du développeur.

## Tests

Uniquement des tests unitaires, avec `pytest` : pas de test d'intégration, ni de test de bout en bout dans un navigateur. Les fonctions qui exécutent du SQL se testent sur une base SQLite en mémoire, car une requête fausse ne se voit qu'à l'exécution (ADR-0006).

## Principes de code

Règles générales, valables pour tout langage ; les conventions ci-dessus
priment.

- **Réutiliser avant d'écrire** : avant tout code neuf, chercher dans
  cet ordre ce que le dépôt a déjà (fonction, composant, motif), puis la
  bibliothèque standard, puis une dépendance déjà installée ; jamais de
  dépendance nouvelle pour quelques lignes.
- **Paresseux sur la solution, pas sur le changement** : la plus petite
  solution qui répond à la demande, mais un changement complet —
  appelants, tests, fixtures, configuration et documentation compris.
- **Cause racine, une seule fois** : avant de corriger, repérer tous les
  appelants de ce qu'on touche, puis corriger dans le code partagé
  plutôt qu'appelant par appelant.
- **Style fonctionnel** : fonctions courtes à responsabilité unique,
  complexité faible ; pas de classe là où une fonction suffit.
- **Fonctions pures, effets de bord aux frontières** : le calcul d'un
  côté, les I/O (base, fichiers, réseau) de l'autre.
- **Pas de mutation des arguments** : renvoyer une nouvelle valeur plutôt
  que modifier l'objet ou la collection reçus.
- **Générateurs (ou flux) plutôt que listes complètes** pour tout volume
  de données important.
- **Composition plutôt qu'héritage.**
- **DRY, KISS, YAGNI, SOLID** : pas de paramètre, d'option ni
  d'abstraction que la demande n'exige pas ; étendre par ajout plutôt que
  par modification du code appelant.
- **Règle de trois** : factoriser à la troisième occurrence, pas avant —
  DRY ne l'emporte pas sur YAGNI et KISS.
- **Fail fast** : valider en entrée et lever une erreur précise ; jamais
  d'erreur avalée en silence ni de valeur de repli qui masque un échec.
- **Moindre surprise** : une fonction fait ce que son nom dit, sans effet
  caché (un `read_*` n'écrit jamais).
- **CRUD** : repos et routes se nomment et se découpent en `create` /
  `read` / `list` / `update` / `delete`.
- **Explicite plutôt qu'implicite** : noms clairs et descriptifs,
  constantes nommées en tête de leur portée, pas de nombre magique.
- **Pas de code commenté ni de trace de débogage.**
- **Une docstring dit pourquoi**, jamais ce que le code montre déjà. Le
  commentaire d'une constante, lui, décrit ce qu'elle est.
- **Déplacer n'est pas alléger** : un code déplacé ou fusionné garde sa
  validation et sa gestion d'erreurs.
- **Ne jamais rogner** sur la validation aux frontières, la gestion des
  erreurs qui évite une perte de données, la sécurité et
  l'accessibilité.
- **Règle du boy scout, bornée** : laisser propre ce qu'on touche, mais ne
  rien faire au-delà de la demande — le reste se **signale**, il ne se
  corrige pas d'office. Un défaut antérieur au travail en cours, ou une
  remarque de relecture non bloquante, s'inscrit dans `docs/differe.md` ;
  tout autre défaut que ce travail introduit se corrige tout de suite.
