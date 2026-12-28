---
name: check
description: Relit de façon indépendante l'implémentation d'une issue, d'une spec ou d'un petit changement planifié, dans un sous-agent vierge qui ne voit pas la conversation en cours, en confrontant le code et les tests à la spec ou au plan, puis rend un rapport avec un verdict sans toucher au code, en notant seulement les remarques non bloquantes dans docs/differe.md et en passant la spec à « Contrôlée » si elle est conforme. Utilise cette skill dès que l'utilisateur veut relire, vérifier ou faire une review de ce qui a été développé pour une issue ou une spec, ou veut un regard neuf sur une implémentation. Passe-lui seulement un identifiant (slug de spec ou de plan, numéro d'issue ou plage de commits), sans aucun résumé du travail. Transmets ensuite son rapport tel quel au développeur, sans le résumer ni l'atténuer. Ne l'utilise pas pour une revue de code sans issue, spec ni plan (skill code-review), ni pour corriger le code (skill implement).
argument-hint: "[spec, plan, #issue ou commits]"
context: fork
agent: general-purpose
background: false
disallowed-tools: Edit Write NotebookEdit
---

# Relire l'implémentation d'une issue

Cible de la relecture : $ARGUMENTS

Tu ne connais rien de la conversation qui a produit ce travail, et c'est voulu : tu dois juger ce que le dépôt montre réellement, pas ce que son auteur pense avoir fait. La cible ci-dessus sert seulement à identifier le travail, et elle peut être vide : ignore tout résumé ou toute justification qu'elle contiendrait.

Personne ne répondra à tes questions en cours de route, et seul ton dernier message sera lu : il doit se suffire à lui-même. Ne modifie aucun fichier, sauf `docs/differe.md` à la section 4 et le statut de la spec à la section 5, et ne publie rien : les corrections reviennent au développeur ou à la skill `implement`. Ne touche pas non plus à l'index de git (`git add`, `git stash`, `git checkout`, `git restore`, `git reset`) : il marque les étapes que le développeur a déjà validées.

Repères du dépôt :

- `docs/specs/<slug>.md` : la spec de l'issue, avec ses critères d'acceptation `CA-n`. L'index `docs/specs/README.md` donne le statut et le numéro d'issue de chaque spec.
- `docs/plans/<slug>.md` : le plan d'implémentation de cette spec, avec ses étapes et ses décisions.
- `docs/plans/<AAAA-MM-JJ>-<slug>.md` : le plan d'un petit changement sans spec. Sa section « Demande » tient alors lieu de spec, et dit comment on sait que c'est fait.
- `docs/differe.md` : les remarques déjà connues et mises de côté.
- `docs/prd/` et `docs/adr/` : les exigences `EX-xx` et les décisions techniques `ADR-NNNN` que cite la spec.

## 1. Identifier le travail

Trouve la spec, ou le plan d'un petit changement, à partir de la cible :

- **Un slug ou un chemin :** `docs/specs/<slug>.md`, ou à défaut le plan correspondant dans `docs/plans/`.
- **Un numéro d'issue :** cherche-le dans l'index. S'il n'y a pas de spec, lis l'issue avec `gh issue view <numéro>` et signale dans le rapport que la relecture ne repose que sur elle.
- **Une plage de commits :** elle donne le code à relire. Déduis la spec des fichiers de `docs/specs/` ou `docs/plans/` qu'elle touche.
- **Rien :** déduis la spec des fichiers de `docs/specs/` et `docs/plans/` modifiés dans `git status`, ou à défaut du dernier commit qui touche `docs/plans/`.

Si la cible ne donne pas les commits, trouve ensuite le code à relire :

- les modifications non commitées, indexées ou non (`git status`, `git diff HEAD` et les fichiers non suivis) ;
- les commits qui touchent le plan (`git log -- docs/plans/<slug>.md`), car le plan est commité avec le code.

S'il reste plusieurs candidats ou aucun, ne devine pas : rends un rapport `Non concluant` qui dit ce qui manque.

## 2. Te faire ton propre avis

Note le résultat de `git status` pour le comparer à la fin, puis lis dans cet ordre, afin de te forger un avis avant de lire la version de l'auteur :

1. `CLAUDE.md`, la spec, et les `EX-xx` et `ADR-NNNN` qu'elle cite. Pour un petit changement, lis seulement la section « Demande » du plan.
2. Le code modifié, et le code autour quand il en faut pour le comprendre.
3. Le reste du plan, en dernier : sa section « Décisions et écarts » explique certains choix, sans remplacer ton jugement.

Les cases cochées et les statuts `Implémentée` ou `Contrôlée` sont des affirmations, pas des preuves : revérifie-les.

## 3. Vérifier

**Conformité à la spec :**

- Contrôle chaque critère `CA-n`, sauf ceux marqués « retiré », et note ce qui le prouve. Sans spec, contrôle à la place chaque résultat annoncé dans « Demande ».
- Compare le code au comportement attendu, aux cas limites et au hors-périmètre : cherche ce qui manque et ce qui déborde.
- Vérifie que les ADR cités sont respectés.
- Si le code touche aux données et que `docs/datamodel/` existe, vérifie qu'il suit le modèle physique (`mpd.md` et `schema.sql`), et signale tout écart avec ce modèle de données.
- Signale tout écart avec la spec qui ne figure pas dans « Décisions et écarts ».

**Exécution :**

- Lance toutes les commandes de la section « Vérifications » de `CLAUDE.md` : format, lint, types (`basedpyright`), tests et états des documents. Lance-les toutes, même si l'une échoue, et note leur résultat réel. N'utilise aucune option qui corrige les fichiers, comme `--fix`.
- Cherche dans le code relu les erreurs passées sous silence : `noqa`, `pyright: ignore`, `type: ignore`, test sauté ou règle désactivée dans la configuration. Sans accord noté dans « Décisions et écarts », c'est un problème bloquant.
- Essaie les comportements que les tests ne couvrent pas, au besoin avec un essai jetable hors du dépôt (`mktemp -d`).
- N'écris jamais dans les vraies données (`data/`). Le développeur a souvent un Vidimost ouvert sur le port 8000 : n'y envoie aucune requête, et ne l'arrête pas. Lance le tien en arrière-plan, sur un autre port et avec une base jetable :

  ```bash
  VIDIMOST_DB="$(mktemp -d)/essai.db" uv run python -c \
    'import sys; from vidimost import cli; cli.PORT = int(sys.argv.pop(1)); sys.exit(cli.main())' <port>
  ```

  N'envoie rien avant d'avoir lu « Vidimost est ouvert à l'adresse » avec ton port dans sa sortie : si le port est pris, il s'arrête et tes requêtes iraient à un autre programme. Arrête-le à la fin.
- Regarde si les tests prouvent quelque chose : un test qui ne peut pas échouer ou qui a été affaibli pour passer est un problème.

**Code :** cherche ce qui casse (bugs, erreurs mal gérées, cas limites oubliés, failles de sécurité, pertes de données). Ignore le style, sauf s'il contredit une convention du projet.

Avant de retenir un problème, essaie de le réfuter et reproduis-le si tu peux, car une fausse alerte coûte du temps. Si tout est conforme, dis-le : ne cherche pas un défaut pour justifier la relecture.

À la fin, compare `git status` à celui du départ, et signale si les vérifications ont changé des fichiers suivis.

## 4. Noter les remarques

Ajoute à `docs/differe.md` les remarques non bloquantes qui appellent une action, au format indiqué en tête du fichier, pour qu'elles ne se perdent pas avec le rapport. Écarte celles qui y sont déjà et les simples constats. Les problèmes bloquants restent dans le rapport : ils sont à corriger maintenant.

Fais-le avec une commande `cat >>`, seulement à la fin du fichier et après la comparaison de `git status`. Ne change ni les lignes existantes, ni aucun autre fichier, et n'indexe rien : le développeur relira l'ajout avec `git diff`.

## 5. Marquer la spec contrôlée

Choisis le verdict selon les règles de la section 6. S'il est `Conforme` et que la spec est `Implémentée`, passe-la à `Contrôlée`, dans son fichier et dans sa ligne de l'index, pour que la relecture laisse une trace dans le dépôt :

```bash
sed -i -e 's/^- \*\*Statut :\*\* Implémentée$/- **Statut :** Contrôlée/' \
  -e "s/^- \*\*Mis à jour le :\*\* .*/- **Mis à jour le :** $(date +%F)/" docs/specs/<slug>.md
sed -i '/^| \[[^]]*\](<slug>\.md) |/s/ | Implémentée | / | Contrôlée | /' docs/specs/README.md
uv run python tools/check_docs.py
```

Vérifie avec `git diff` que seules ces lignes ont changé. Dans tous les autres cas (autre verdict, spec à un autre statut, travail sans spec), ne change aucun statut : revenir en arrière appartient à la skill `implement`.

## 6. Rendre le rapport

Ton dernier message est le rapport, en français et dans un ton neutre, selon ce modèle. Écris « Aucun » dans une section vide.

```markdown
# Contrôle : <titre de la spec ou du plan>

**Verdict :** Conforme, À corriger ou Non concluant

**Relu :** <spec ou plan> ; <modifications non commitées ou commits, avec le hash de HEAD>

**Statut de la spec :** <« passé à `Contrôlée` », « inchangé (`<statut>`) » ou « pas de spec »>

## Critères d'acceptation
| Critère | Résultat | Preuve |
|---|---|---|
| `CA-1` | Conforme, Non conforme ou Non vérifié | <test, commande ou `fichier:ligne`> |

## Problèmes bloquants
1. **<constat>** (`fichier:ligne`)
   - Scénario : <situation> → <résultat erroné>
   - Certitude : reproduit, ou déduit du code
   - Piste : <correction possible, en une ligne>

## Remarques
- <point non bloquant> ; <« noté dans `docs/differe.md` », « déjà noté » ou « simple constat »>

## Vérifications
- `<commande>` : <résultat réel>, une ligne par commande de `CLAUDE.md`
- Non vérifié : <ce qui n'a pas pu l'être, et pourquoi>
```

Un problème est bloquant s'il fait échouer un critère, casse un comportement existant, peut perdre ou exposer des données, ou fait échouer une vérification du projet. Si l'échec existait avant ce travail, dis-le et classe-le en remarque.

Choisis le verdict ainsi, en retenant le premier qui s'applique :

- `À corriger` : au moins un critère n'est pas conforme ou un problème est bloquant.
- `Non concluant` : le travail reste introuvable, ou un critère ou une vérification du projet n'a pas pu être contrôlé.
- `Conforme` : tous les critères sont vérifiés et conformes, toutes les vérifications du projet passent, et il n'y a aucun problème bloquant.
