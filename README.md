# Vidimost

Vidimost conserve des données relevées chaque jour (sommeil, météo, sport…), calcule leurs résumés par semaine, par mois et par année, et montre leur évolution. Il s'utilise dans le navigateur. Le programme et les données restent sur votre machine.

Le projet débute : pour l'instant, Vidimost permet de créer ses groupes et ses mesures, puis de saisir et de corriger ses journées, mais pas encore d'en voir les résumés. La suite est décrite dans les [specs](docs/specs/README.md).

## Installer

Il faut Linux (ou WSL sous Windows), Python 3.12 ou plus et [uv](https://docs.astral.sh/uv/getting-started/installation/). Depuis le dossier du projet :

```bash
uv sync
```

## Lancer

```bash
uv run vidimost
```

Ouvrez ensuite <http://127.0.0.1:8000> dans votre navigateur, puis la page « Mesures » pour créer un groupe, comme « météo », et ses mesures, comme « température ». `Ctrl+C` arrête le programme.

La page « Journée » s'ouvre sur aujourd'hui et mène aux jours passés. `Entrée` passe au champ suivant et `Ctrl+Entrée` enregistre. Un champ vide compte comme une absence de valeur, et non comme zéro.

La page n'est accessible que depuis cette machine.

## Vos données

Elles sont dans `data/vidimost.db`, créé au premier démarrage. Git ignore ce dossier, et seul votre compte peut lire le fichier.

**Gardez une copie ailleurs que dans le dossier du projet** : supprimer ce dossier ou lancer `git clean -x` efface aussi vos données. Arrêtez Vidimost avant de copier le fichier, sinon la copie peut être abîmée.

Pour faire des essais sans toucher à vos données, indiquez un autre fichier, dans un dossier qui existe déjà :

```bash
VIDIMOST_DB=/tmp/essai.db uv run vidimost
```

## Vérifier

Ces commandes contrôlent le format, les règles de code, les types, les tests et l'état des documents :

```bash
uv run ruff format --check .
uv run ruff check .
uv run basedpyright
uv run pytest
uv run python tools/check_docs.py
```

## Documentation

- [Besoins du produit](docs/prd/produit.md)
- [Specs](docs/specs/README.md)
- [Décisions d'architecture](docs/adr/)
- [Modèle de données](docs/datamodel/mpd.md)
