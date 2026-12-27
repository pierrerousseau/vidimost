---
name: prd
description: Rédige ou met à jour le PRD (Product Requirements Document) du projet, dans docs/prd/, à partir d'un court entretien avec l'utilisateur. À utiliser dès que l'utilisateur parle de PRD, cahier des charges, spécifications produit, expression de besoin, cadrage ou périmètre du MVP, ou qu'il décrit une idée de produit ou de fonctionnalité à formaliser avant de coder, même sans prononcer le mot « PRD ». Ne pas utiliser pour un plan d'implémentation technique ou un découpage en tâches de développement.
---

# Générer un PRD

Le PRD dit quel problème on résout, pour qui, et à quoi on reconnaîtra que c'est réussi. Il sert ensuite de référence pour décider et pour coder. Un besoin inventé qui s'y glisse finit donc en code inutile : tout ce qu'il affirme doit venir de l'utilisateur, d'une source citée, ou être signalé comme hypothèse.

## 1. Rassembler l'existant

Lire `docs/prd/`, le `README` et `CLAUDE.md` s'ils existent, et relire la conversation. Ne jamais redemander une information déjà donnée.

Déterminer ensuite le cas :

- **Produit** : la vision d'ensemble, dans `docs/prd/produit.md`. C'est le cas par défaut si ce fichier n'existe pas.
- **Fonctionnalité** : un sujet précis, dans `docs/prd/<nom-en-kebab-case>.md`. Renvoyer au PRD produit au lieu de le recopier, et signaler toute contradiction avec lui.
- **Mise à jour** : modifier le fichier existant sans réécrire les parties non concernées.

## 2. Mener l'entretien

Poser au plus 4 questions par tour, les plus structurantes d'abord, car la réponse sur le problème change souvent les questions suivantes :

1. Le problème : qui le rencontre, dans quelle situation, et comment fait cette personne aujourd'hui ?
2. Le résultat attendu : qu'est-ce qui change pour elle, et comment le mesurer ?
3. Le périmètre : quelle est la plus petite version utile, et qu'est-ce qui en est exclu ?
4. Les contraintes : délai, budget, données personnelles, réglementation, technique imposée.

Quand une réponse reste vague (« simple », « rapide », « pour tout le monde »), demander un exemple concret ou un chiffre. Quand l'utilisateur décrit une solution, remonter au besoin qu'elle sert.

Deux tours suffisent en général. S'arrêter dès que le problème, la cible et le périmètre sont clairs : le reste va dans les questions ouvertes. Si l'utilisateur veut un premier jet tout de suite, le rédiger avec des hypothèses signalées.

## 3. Rédiger

Écrire en français, dans un ton neutre et professionnel, quel que soit le ton du chat. Viser 1 à 3 pages : un PRD trop long n'est ni lu ni tenu à jour. Supprimer une section sans contenu utile au lieu de la remplir.

```markdown
# PRD : <nom>

Statut : brouillon | validé · Mis à jour le <AAAA-MM-JJ>

## Résumé
<3 phrases au plus : le problème, pour qui, ce qu'on propose.>

## Problème
<La situation actuelle, ses conséquences, les preuves disponibles.>

## Utilisateurs
<Le public principal et son contexte d'usage, puis les publics secondaires.>

## Objectifs et mesures
| Objectif | Mesure | Cible |
|---|---|---|

## Périmètre
### Dans la première version
### Plus tard
### Hors périmètre
<Chaque exclusion avec sa raison.>

## Exigences
### EX-01 : <titre> (indispensable | important | optionnel)
En tant que <utilisateur>, je veux <action> afin de <bénéfice>.
Critères d'acceptation :
- <résultat observable, vérifiable par oui ou non>

## Contraintes
<Performance, sécurité, données personnelles, accessibilité, délai, budget.>

## Risques et hypothèses
<Pour chaque hypothèse : comment la vérifier.>

## Questions ouvertes
<Pour chaque question : ce qu'elle bloque.>
```

Règles de rédaction :

- **Hypothèses** : marquer `[hypothèse]` toute affirmation déduite, à l'endroit où elle apparaît. Cela vaut surtout pour les chiffres : sans donnée, écrire « à définir ».
- **Critères vérifiables** : « La recherche affiche ses résultats en moins de 2 s » se teste, « la recherche est rapide » non.
- **Priorités réelles** : est indispensable ce sans quoi la première version ne sert à rien. Si tout l'est, revoir le périmètre avec l'utilisateur.
- **Le quoi, pas le comment** : garder l'architecture et le choix des outils hors du PRD, sauf s'ils sont imposés ; ils vont alors dans les contraintes.
- **Identifiants uniques et stables** : la numérotation `EX-xx` est commune à tous les PRD de `docs/prd/`. Une nouvelle exigence prend le numéro qui suit le plus grand déjà utilisé, tous fichiers confondus, pour qu'un `EX-xx` cité seul reste sans ambiguïté. Ne jamais renuméroter ni réutiliser un `EX-xx`, car le code, les tests et les tickets peuvent y faire référence. Marquer une exigence abandonnée « retirée », avec la raison.

## 4. Relire et remettre

Avant de livrer, vérifier que chaque exigence sert un objectif, que chaque objectif est couvert, et que rien de hors périmètre ne revient dans les exigences.

Donner ensuite dans le chat le lien vers le fichier, les hypothèses à confirmer et les questions ouvertes les plus bloquantes, sans recopier le document. Le statut reste « brouillon » tant que l'utilisateur ne l'a pas explicitement validé.
