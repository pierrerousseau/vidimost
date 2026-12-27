# Plan : Marquer une spec comme contrôlée

- **Origine :** demande directe
- **Statut :** Terminé
- **Mis à jour le :** 2026-12-27

## Demande

Rien ne dit aujourd'hui si une spec `Implémentée` a été relue par la skill `check` : son rapport disparaît avec la conversation. Un nouveau statut, `Contrôlée`, suit `Implémentée` et se lit dans la spec comme dans l'index.

C'est fait quand :

- une relecture au verdict `Conforme` passe la spec et sa ligne de l'index à `Contrôlée`, et qu'un autre verdict ne change pas le statut ;
- `tools/check_docs.py` accepte ce statut avec les mêmes exigences que `Implémentée` : critères cochés et plan `Terminé` ;
- les autres skills traitent une spec `Contrôlée` comme une spec `Implémentée`.

## Approche

Un statut de plus, plutôt qu'une colonne ou une ligne à part : il réutilise l'index et le contrôle de cohérence existants. La skill `check` l'écrit elle-même, car elle seule connaît le verdict ; le développeur relit l'ajout avec `git diff`, comme pour `docs/differe.md`. Aucun ADR n'est concerné.

## Étapes

- [x] **1. Le contrôle des documents accepte le statut `Contrôlée`**
  - Modifications : `tools/check_docs.py`, `tests/test_check_docs.py`
  - Vérification : tests : statut accepté pour une spec ; signalé si un critère n'est pas coché, si le plan manque ou s'il n'est pas `Terminé`
- [x] **2. Les skills posent et reconnaissent le statut `Contrôlée`**
  - Modifications : `.claude/skills/check/SKILL.md` (pose le statut si le verdict est `Conforme`, et le dit dans le rapport), `.claude/skills/implement/SKILL.md` (dépendance satisfaite), `.claude/skills/spec/SKILL.md` (sens du statut, retour en `Brouillon` si le fond change)
  - Vérification : relecture des trois skills, puis essai réel avec `/check creer-mesures`

## Décisions et écarts

- L'essai réel de l'étape 2 a écrit des données de test dans `data/vidimost.db`, car la relecture a envoyé ses requêtes au Vidimost déjà ouvert. Faut-il l'empêcher ici ? : oui. La skill `check` impose désormais un autre port et une base jetable. Les lignes ajoutées ont été supprimées de la base, après une copie.
