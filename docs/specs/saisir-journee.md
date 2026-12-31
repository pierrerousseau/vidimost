# Spec : Saisir et corriger une journée

- **Statut :** Contrôlée
- **Issue :** à créer
- **Mis à jour le :** 2026-12-31
- **Références :** `EX-01` (ordre du formulaire, mesure ajoutée après coup), `EX-02`, `EX-03` ([PRD](../prd/produit.md)), [ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md), [ADR-0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md), [dictionnaire de données](../datamodel/dd.md)
- **Dépend de :** [Créer ses groupes et ses mesures](creer-mesures.md)
- **Modifiée par :** [Commenter une journée en positif et en négatif](commenter-journee.md) : le commentaire libre devient deux listes, « Positif » et « Négatif ».

## User story

En tant que personne qui suit ses données, je veux enregistrer et corriger les valeurs d'une journée, afin de constituer un historique fiable.

## Contexte

Vidimost sait créer des mesures, mais pas encore recevoir leurs valeurs. La saisie revient chaque jour et peut compter une cinquantaine de valeurs : elle doit pouvoir se faire entièrement au clavier.

## Comportement attendu

1. L'accueil a un lien vers la page « Journée », qui s'ouvre sur aujourd'hui, à la date de la machine.
2. La page affiche la date et un champ par mesure suivie, avec son unité, dans l'ordre des groupes et des mesures, puis un commentaire libre. Les valeurs déjà enregistrées y figurent.
3. Des liens « Jour précédent » et « Jour suivant » et un champ de date mènent aux autres journées, passées ou présente.
4. `Entrée` passe au champ suivant, sauf dans le commentaire, où elle va à la ligne. `Ctrl+Entrée` ou le bouton « Enregistrer » enregistre la journée.
5. Après l'enregistrement, la même journée reste affichée avec une confirmation. Recharger la page n'enregistre rien de nouveau.

Un nombre s'écrit avec des chiffres, un signe moins facultatif et une virgule ou un point décimal, avec 15 chiffres au plus : au-delà, la base ne le garderait pas exactement. Il est réaffiché avec une virgule, sans arrondi.

### Cas limites et erreurs

- Si un champ est vide ou ne contient que des espaces, alors la mesure n'a pas de valeur ce jour-là, ce qui reste distinct de zéro. Vider un champ déjà rempli efface sa valeur.
- Si une valeur n'est pas un nombre alors que la mesure en attend un, comme `12;5`, `1 200` ou `abc`, ou si un nombre dépasse 15 chiffres, alors rien n'est enregistré. La page réapparaît avec toute la saisie et, pour chaque champ refusé, un message qui nomme la mesure.
- Si une journée enregistrée n'a plus ni valeur ni commentaire, alors elle est supprimée. Enregistrer un formulaire vide ne crée pas de journée.
- Si la date demandée est future ou n'existe pas, alors elle est refusée avec un message, et rien n'est enregistré. « Jour suivant » est absent pour aujourd'hui.
- Si minuit passe pendant la saisie, alors les valeurs vont à la journée affichée.
- Si une mesure n'est pas dans le formulaire, parce qu'elle n'est plus suivie ou qu'elle vient d'être créée, alors l'enregistrement ne touche pas à ses valeurs.
- Si je quitte la page avec des changements non enregistrés, alors le navigateur demande une confirmation.
- Si aucune mesure n'est suivie, alors la page invite à en créer une et mène à la page « Mesures », sans proposer de commentaire.
- Si une demande d'enregistrement vient d'un autre site, alors elle est refusée.

## Hors périmètre

- Les résumés, justes après une correction (`EX-03`) : spec de consultation des résumés.
- L'import de l'historique, et l'arrêt du suivi d'une mesure : specs suivantes de l'[index](README.md).
- Modifier plusieurs journées à la fois (ADR-0005).

## Critères d'acceptation

- [x] **CA-1 :** Quand j'ouvre la page « Journée » depuis l'accueil, alors aujourd'hui s'affiche, avec les mesures suivies dans l'ordre choisi et leur unité.
- [x] **CA-2 :** Quand j'enregistre une partie des valeurs et un commentaire, puis que je rouvre la journée pour la compléter, alors tout ce qui a été saisi est présent.
- [x] **CA-3 :** Quand je saisis `0` pour une mesure et rien pour une autre, alors la première vaut zéro et la seconde n'a pas de valeur.
- [x] **CA-4 :** Quand je saisis `12,5`, `12.5` ou `-3`, alors le nombre est accepté et réaffiché `12,5`, `12,5` ou `-3`.
- [x] **CA-5 :** Quand un nombre est mal écrit, comme `12;5`, ou dépasse 15 chiffres, alors rien n'est enregistré, un message nomme la mesure, et toute ma saisie est conservée.
- [x] **CA-6 :** Quand je corrige ou vide une valeur d'une journée passée, alors la correction est enregistrée et les autres valeurs ne changent pas.
- [x] **CA-7 :** Quand je vide tous les champs d'une journée, alors elle n'existe plus dans la base.
- [x] **CA-8 :** Quand je demande un jour futur ou une date qui n'existe pas, alors un message l'indique et rien n'est enregistré.
- [x] **CA-9 :** Quand je saisis une journée d'une cinquantaine de mesures, alors `Entrée`, `Tab` et `Ctrl+Entrée` suffisent, sans souris.
- [x] **CA-10 :** Quand je change de jour sans avoir enregistré mes changements, alors une confirmation m'est demandée ; sans changement, aucune ne l'est.
- [x] **CA-11 :** Quand j'ajoute une mesure après coup, alors elle apparaît sans valeur dans les journées passées, et je peux la renseigner.
- [x] **CA-12 :** Quand une journée contient la valeur d'une mesure absente du formulaire, alors l'enregistrer ou en vider les champs conserve cette valeur.
- [x] **CA-13 :** Quand aucune mesure n'est suivie, alors la page invite à en créer une.
- [x] **CA-14 :** Quand une demande d'enregistrement vient d'un autre site, alors elle est refusée et rien n'est enregistré.

## Repères techniques

Les tables `daily_entry` et `daily_value` existent déjà. Le contrôle des valeurs se fait côté serveur ; le JavaScript se limite au clavier et à la confirmation de sortie (ADR-0005). Une journée s'enregistre en entier ou pas du tout.
