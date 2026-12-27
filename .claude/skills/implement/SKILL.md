---
name: implement
description: Implémente une spec issue de la skill spec (docs/specs/) ou directement un petit changement sans spec, en écrivant d'abord dans docs/plans/ un plan à faire valider, puis en codant une étape à la fois, chacune relue par le développeur puis indexée dans git une fois validée. Utilise cette skill dès que l'utilisateur veut implémenter, développer, coder, ajouter ou modifier quelque chose dans le code, ou reprendre une implémentation en cours, même sans prononcer le mot implémenter. Ne l'utilise pas pour corriger un bug (skill fix), pour rédiger une spec (skill spec), ni pour consigner une décision technique (skill adr).
argument-hint: "[spec ou petit changement]"
---

# Implémenter par étapes relues

Demande : $ARGUMENTS

Le développeur relit le travail étape par étape, pendant qu'il est encore facile d'en changer la direction. L'index de git sert de repère : ce qui est indexé est validé, ce qui ne l'est pas reste à relire. `git diff` ne montre donc jamais que l'étape en cours.

## 1. Choisir le parcours

| Demande | Parcours |
|---|---|
| Correction d'un bug | Passe tout de suite à la skill `fix`, sans écrire de plan. |
| Une spec de `docs/specs/`, issue de la skill `spec` | Suis les sections 2 à 5, une seule spec à la fois. |
| Un changement sans spec | Voir « Petit changement » ci-dessous. |
| Un rapport de la skill `check` au verdict `À corriger` | Voir « Retour de contrôle » ci-dessous. |

Il y a bug quand le code ne fait pas ce qui était prévu. Si le comportement est conforme mais ne convient plus, c'est un changement. Une correction demandée pendant la relecture d'une étape fait partie de cette étape et reste ici.

Si aucune demande n'est précisée, cherche un plan `En cours` dans `docs/plans/`, puis les specs `Validée` de `docs/specs/README.md`, et propose un choix.

**Petit changement.** Estime le nombre d'étapes avant d'écrire quoi que ce soit, selon les règles de la section 3. S'il en faut plus de 2, ne code pas : dis pourquoi et demande au développeur s'il veut lancer la skill `spec`. Ne grossis pas les étapes pour passer sous cette limite. Si l'estimation est dépassée en cours de route, arrête-toi et pose la même question. Si le changement modifie un comportement décrit par une spec, propose aussi de mettre cette spec à jour.

**Retour de contrôle.** Reprends le plan relu et ajoute-lui une étape par critère non conforme ou problème bloquant, même s'il s'agit d'un bug. Ces étapes ne comptent pas dans la limite des petits changements. Vérifie d'abord chaque constat dans le code, et dis lesquels te semblent faux au lieu de les corriger. Repasse le plan à `En cours`, décoche les critères non conformes dans la spec, et repasse la spec et sa ligne de l'index à `Validée`. Fais valider ces étapes, puis suis les sections 4 et 5.

## 2. Préparer

Lis `CLAUDE.md`, la spec et ce qu'elle cite (exigences, ADR, specs dont elle dépend), `docs/datamodel/` si le travail touche aux données, et le code concerné. Vérifie ensuite :

- **La spec est prête.** Si elle est en `Brouillon`, si une question bloquante reste ouverte ou si une spec dont elle dépend n'est ni `Implémentée` ni `Contrôlée`, signale-le et attends la décision du développeur : le code devrait sinon deviner ce qui manque.
- **Un plan existe déjà.** Reprends-le à la première étape non cochée. Les modifications non indexées appartiennent sans doute à cette étape : relis-les avant de continuer.
- **Des remarques attendent.** Lis `docs/differe.md` et signale celles qui touchent au code concerné : le développeur décide si le plan les traite.
- **Le dépôt est propre.** Regarde `git status`. Si des modifications sans rapport sont présentes, indexées ou non, demande quoi en faire avant de coder, car elles se mêleraient à la relecture et au commit.

## 3. Écrire le plan

Écris le plan en français, dans un ton neutre, quel que soit le ton du chat :

- pour une spec : `docs/plans/<slug de la spec>.md` ;
- pour un petit changement : `docs/plans/<AAAA-MM-JJ>-<slug>.md`. Ce fichier en est la seule trace écrite : il doit suffire à comprendre plus tard ce qui a changé et pourquoi.

```markdown
# Plan : <titre>

- **Origine :** [<titre de la spec>](../specs/<slug>.md) ou « demande directe »
- **Statut :** À valider
- **Mis à jour le :** AAAA-MM-JJ

## Demande
<Petit changement seulement : ce qui est demandé, pourquoi, et comment on saura que c'est fait.>

## Approche
2 ou 3 phrases : comment on s'y prend, et les ADR qui s'appliquent.

## Étapes
- [ ] **1. <résultat de l'étape>**
  - Modifications : <parties du code concernées>
  - Vérification : <commande ou contrôle qui prouve que ça marche>
  - Critères : `CA-1`, `CA-2`

## Décisions et écarts
- <question posée> : <réponse du développeur>, et ce que ça change
```

Découpe le travail pour la relecture :

- **Une étape porte sur une seule idée** et se relit en quelques minutes. Sépare un renommage ou un déplacement de code d'un changement de comportement : mélangés, ils sont illisibles dans un diff.
- **Chaque étape laisse le projet en état de marche**, avec ses propres tests. S'il n'y a pas encore d'outil de test, pose la question au lieu d'en choisir un.
- **Chaque critère `CA-n` de la spec est couvert** par au moins une étape. Une étape sans critère doit être une préparation indispensable.
- **Au-delà de 7 étapes environ**, la spec est sans doute trop grosse : propose de la découper avec la skill `spec`.

Présente le plan, puis termine ton message et attends. Ne code rien avant la validation explicite du développeur. Une fois le plan validé, passe-le à `En cours` et indexe-le avec `git add`, pour que `git diff` ne montre ensuite que du code.

## 4. Coder une étape, la faire relire, l'indexer

Pour chaque étape :

1. **Coder** uniquement cette étape, en suivant les ADR acceptés et les conventions du code. Ce que tu remarques d'autre, note-le dans `docs/differe.md`, au format indiqué en tête du fichier, sans y toucher dans le code. Un défaut introduit par l'étape se corrige tout de suite.
2. **Vérifier** avec le contrôle prévu dans le plan, puis avec les commandes de la section « Vérifications » de `CLAUDE.md`.
3. **Préparer la relecture** : lance `git add -N <fichier>` sur chaque nouveau fichier, sinon il n'apparaîtrait pas dans `git diff`. N'indexe aucun contenu.
4. **Faire une pause** : termine ton message et attends, même si tout semble bon. Donne :
   - **Fait :** le résultat et les fichiers modifiés ;
   - **Vérifié :** les commandes lancées et leur résultat réel, échecs compris ;
   - **À regarder :** les choix discutables et les passages délicats ;
   - **Noté :** les remarques ajoutées à `docs/differe.md`, s'il y en a ;
   - **Suite :** l'étape suivante, en une ligne.
5. **Corriger** si le développeur le demande, revérifier, puis refaire une pause.
6. **Indexer une fois l'étape validée** : relis `git diff`, car le développeur a pu retoucher le code, coche l'étape dans le plan, puis lance `git add` en nommant les fichiers de l'étape, le plan, et `docs/differe.md` s'il a changé. N'utilise ni `git add -A` ni `git add .`, qui prendraient aussi ce qui n'a pas été relu. Vérifie avec `git status` qu'il ne reste rien de l'étape, puis passe à la suivante.

Une question ou une remarque ne vaut pas validation. Dans le doute, demande. Si une étape déjà validée doit changer, dis-le : la modification apparaîtra dans `git diff` et sera relue comme le reste.

### Demander plutôt que deviner

Interroge le développeur avant de coder la partie concernée si la spec permet plusieurs lectures d'un comportement visible, si le code existant la contredit, si les étapes restantes doivent changer nettement, ou si un choix coûteux à défaire n'est couvert par aucun ADR (propose alors la skill `adr`). Donne les options et ta recommandation.

Les choix internes, comme les noms ou la structure du code, te reviennent. Mentionne les plus importants dans la pause.

Note chaque réponse dans « Décisions et écarts ». Si elle change le comportement attendu, mets aussi la spec à jour : la réponse vaut validation, donc la spec reste `Validée`.

## 5. Terminer

Après la validation de la dernière étape :

1. Relance toutes les commandes de la section « Vérifications » de `CLAUDE.md`.
2. Pour une spec, contrôle chaque critère `CA-n` et coche ceux que tu as réellement vérifiés. Demande au développeur de confirmer ceux qui se contrôlent à la main. Si tous sont cochés, passe la spec et sa ligne de l'index à `Implémentée`. Sinon, garde `Validée` et dis ce qui manque.
3. Retire de `docs/differe.md` les remarques que ce travail a réglées, et ajoutes-y les limites connues qui restent.
4. Passe le plan à `Terminé` si tout est fait, relance `uv run python tools/check_docs.py` pour contrôler les états, et montre ces dernières modifications de documents avant de les indexer.
5. Propose un message de commit au format de `CLAUDE.md`, qui couvre tout ce qui est indexé. Rappelle les écarts avec la spec et ce qui n'a pas pu être vérifié.
6. Propose aussi une relecture indépendante avec `/check <slug>`, avant ou après le commit. Si elle est conforme, elle passe la spec à `Contrôlée` sans l'indexer : ce changement reste à relire et à commiter.

Ne commite que sur demande, et ne pousse jamais.
