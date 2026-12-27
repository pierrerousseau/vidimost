---
name: adr
description: Consigne une décision d'architecture dans un ADR (Architecture Decision Record), dans docs/adr/, avec son contexte, les options comparées et ses conséquences. À utiliser dès que l'utilisateur parle d'ADR, de décision ou de choix d'architecture, hésite entre plusieurs technologies (langage, framework, base de données, hébergement, authentification), veut garder trace du pourquoi d'un choix technique, ou revient sur une décision passée, même sans prononcer le mot « ADR ». Ne pas utiliser pour les besoins produit, qui vont dans le PRD, ni pour un choix de code local et facile à défaire.
argument-hint: "[décision à consigner]"
---

# Consigner une décision d'architecture

Sujet : $ARGUMENTS

Un ADR répond à la question que quelqu'un posera dans un an : « pourquoi a-t-on fait comme ça ? ». Le code montre ce qui a été choisi, mais pas les options écartées, ni les contraintes du moment. C'est ce que l'ADR doit garder.

## 1. Vérifier que le sujet s'y prête

Une décision mérite un ADR si elle coûte cher à défaire, ou si elle surprendra un nouveau venu, et qu'il existait une autre option crédible. Sinon, le dire et proposer un endroit plus adapté : message de commit, commentaire, `CLAUDE.md` pour une convention.

Un ADR porte une seule décision. « PostgreSQL et déploiement sur un VPS » en fait deux, car l'une peut changer sans l'autre.

## 2. Rassembler le contexte

Lire les ADR existants dans `docs/adr/`, puis ce qui touche au sujet dans `docs/prd/`, `docs/datamodel/` et le code. Repérer les ADR que la nouvelle décision contredit ou complète.

Situer ensuite la demande :

- **Décision déjà prise** : ne pas la rejouer. Demander les raisons et les options réellement envisagées si elles manquent. Ne pas inventer après coup une comparaison qui n'a pas eu lieu : écrire qu'aucune autre option n'a été étudiée.
- **Décision à prendre** : comparer 2 à 4 options crédibles selon les critères qui comptent pour ce projet, puis en recommander une. Vérifier dans la documentation officielle ce qui a pu changer (versions, prix, limites, licences) et citer la source. C'est l'utilisateur qui tranche.

Poser 4 questions au plus par tour, sur les seuls points qui peuvent changer le choix : charge attendue, budget, compétences, contraintes imposées. Marquer `[hypothèse]` ce qui reste déduit.

## 3. Rédiger

Créer `docs/adr/<NNNN>-<titre-en-kebab-case>.md`. Le numéro suit le plus grand existant, en partant de `0001`, et n'est jamais réutilisé. Le titre énonce la décision, pas le sujet : « Stocker les données dans PostgreSQL », et non « Base de données ».

Écrire en français, dans un ton neutre, quel que soit le ton du chat. Viser une page.

```markdown
# ADR-<NNNN> : <décision, verbe à l'infinitif>

Statut : proposé · <AAAA-MM-JJ>

## Contexte
<Le problème et les contraintes qui pèsent sur le choix, avec les liens utiles (EX-xx du PRD, autre ADR). Des faits, sans plaider pour une option.>

## Options étudiées
### <Option A>
<Ce qu'elle apporte et ce qu'elle coûte, pour ce projet.>
### <Option B>

## Décision
<Ce qu'on fait, et la raison qui a fait pencher la balance.>

## Conséquences
<Ce qui devient plus simple, ce qui devient plus difficile, ce qu'il faut faire maintenant.>

## À réexaminer si
<Le fait observable qui remettrait la décision en cause.>
```

Une décision sans inconvénient est une décision mal décrite : chercher ce à quoi on renonce. Les raisons doivent tenir à ce projet, car « populaire et éprouvé » vaut pour toutes les options sérieuses.

## 4. Faire vivre les ADR

| Statut | Sens |
|---|---|
| proposé | rédigé, en attente de l'accord de l'utilisateur |
| accepté | en vigueur |
| rejeté | étudié puis écarté, gardé pour ne pas refaire le débat |
| remplacé par ADR-NNNN | une décision plus récente s'applique |
| obsolète | le sujet n'existe plus |

Un ADR reste « proposé » tant que l'utilisateur n'a pas tranché. S'il annonce une décision déjà prise, il est « accepté » d'emblée.

Une fois accepté, son contenu ne change plus, hors coquilles et liens : c'est la trace de ce qu'on savait à cette date. Pour revenir dessus, écrire un nouvel ADR qui cite l'ancien et explique ce qui a changé, puis ne modifier que le statut de l'ancien.

## 5. Remettre

Avant de livrer, vérifier que la décision répond au contexte, qu'elle ne contredit aucun ADR en vigueur sans le remplacer, et que les liens fonctionnent.

Dans le chat, donner le lien vers le fichier, la décision en une phrase et les hypothèses à confirmer. Si l'ADR est « proposé », demander à l'utilisateur de trancher. Signaler les documents que la décision rend inexacts, sans les modifier sans accord. Ne pas commencer la mise en œuvre sans demande.
