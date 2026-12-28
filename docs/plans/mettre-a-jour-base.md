# Plan : Mettre à jour une base existante sans risque

- **Origine :** [Mettre à jour une base existante sans risque](../specs/mettre-a-jour-base.md)
- **Statut :** Terminé
- **Mis à jour le :** 2026-12-28

## Approche

Le code qui applique les migrations sert aussi aux bases existantes : il lit le numéro de la base et n'applique que celles qui manquent, toutes dans une même transaction. Une commande à part fait la copie avec la fonction de sauvegarde de SQLite, puis lance ces migrations. Les six colonnes n'arrivent qu'à l'étape 4, quand la commande existe : aucune étape ne laisse une base ancienne sans solution.

ADR appliqués : [0004](../adr/0004-stocker-les-donnees-dans-sqlite.md) (sauvegarde par SQLite), [0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md) (migrations numérotées, sauvegarde préalable), [0007](../adr/0007-garder-les-donnees-dans-data.md) (essais hors de `data/`).

## Étapes

- [x] **1. Seules les migrations manquantes s'appliquent, toutes ou aucune**
  - Modifications : `vidimost/database.py` (application des migrations), `tests/test_database.py`
  - Vérification : tests avec des migrations fictives : base neuve, base en retard d'une ou de deux versions, base à jour, seconde migration en erreur (la base garde ses données, ses tables et son numéro)
  - Critères : `CA-7` (échec de la mise à jour)
- [x] **2. La base se copie sans risque pour les fichiers existants**
  - Modifications : `vidimost/database.py` (nom et création de la copie), `vidimost/errors.py` si besoin, `tests/test_database.py`
  - Vérification : tests : contenu identique, droits `0600`, nom déjà pris une fois puis deux, copie impossible faute de place (aucun fichier ne reste, base inchangée, message en français)
  - Critères : `CA-4`, `CA-5`, `CA-6`
- [x] **3. `uv run vidimost update-database` copie la base, puis la met à jour**
  - Modifications : `vidimost/cli.py` (choix de la commande, messages), `vidimost/database.py`, `tests/test_cli.py`, `tests/test_database.py`
  - Vérification : un test par cas : base en retard, déjà à jour, absente, étrangère, plus récente, protégée, port pris, mise à jour en échec puis relancée, commande mal écrite ; essai réel avec `VIDIMOST_DB`, dont un arrêt forcé pendant la mise à jour
  - Critères : `CA-6`, `CA-7`, `CA-8`, `CA-9`, `CA-10`, `CA-11`, `CA-13`
- [x] **4. Les six colonnes arrivent, et une base qui ne les a pas empêche le démarrage**
  - Modifications : nouvelle migration `0002`, `docs/datamodel/schema.sql`, `docs/datamodel/mpd.md` (section « Évolution à appliquer » retirée), `vidimost/database.py` (refus au lancement), `tests/test_database.py`
  - Vérification : tests : mêmes tables que `schema.sql` pour une base neuve et pour une base mise à jour, données identiques, refus au lancement sans toucher au fichier, valeurs interdites refusées par les nouvelles colonnes
  - Critères : `CA-1`, `CA-2`, `CA-3`, `CA-12`
- [x] **5. Le `README.md` explique la mise à jour et le retour à une copie**
  - Modifications : `README.md`
  - Vérification : suivre le texte à la lettre sur une base d'essai remplie de données fictives : refus, mise à jour, ouverture des pages, remise en place de la copie
  - Critères : `CA-3`, `CA-14`

## Décisions et écarts

- Traiter aussi la remarque de `docs/differe.md` sur le disque plein à la création d'une base, qui donne une erreur Python brute ? Oui : l'étape 2 donne le même message en français à la création et à la copie.
- Le message du port déjà pris demande maintenant d'arrêter le programme qui l'utilise. Il sert aussi au lancement normal.
- Une base abîmée ou verrouillée par un autre programme empêche désormais le démarrage, avec un message : le lancement lit le numéro de version avec SQLite, et non plus seulement dans l'en-tête du fichier.
- La raison donnée par SQLite pour une panne rare reste en anglais, entre parenthèses, dans un message en français. Seul le disque plein a son propre message.
