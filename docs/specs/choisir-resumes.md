# Spec : Choisir les résumés d'une mesure

- **Statut :** Contrôlée
- **Issue :** à créer
- **Mis à jour le :** 2026-12-27
- **Références :** `EX-01`, `EX-05` (choix du poids), `EX-08` (choix de la progression) ([PRD](../prd/produit.md)), [ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md), [ADR-0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md), [dictionnaire de données](../datamodel/dd.md), [MCD](../datamodel/mcd.md)
- **Dépend de :** [Créer ses groupes et ses mesures](creer-mesures.md)

## User story

En tant que personne qui suit ses données, je veux choisir les résumés de chaque mesure, afin de ne voir que ceux qui ont un sens pour elle.

## Contexte

Une mesure est créée ou importée sans aucun résumé, et rien ne permet encore d'en choisir. L'import du tableur peut en créer une cinquantaine d'un coup : le réglage doit donc se faire pour toutes à la fois. La consultation des résumés a besoin de ces choix.

## Comportement attendu

1. La page « Mesures » a un lien vers la page « Choix des résumés ».
2. Cette page présente un tableau avec une ligne par mesure de type nombre, dans l'ordre des groupes et des mesures. Les choix déjà enregistrés y figurent.
3. Chaque ligne a quatre cases à cocher : moyenne, minimum, maximum et progression.
4. Chaque ligne a aussi une liste « Moyenne pondérée par », qui propose « aucune » et les autres mesures de type nombre, sous la forme « groupe – mesure ». Choisir une mesure en fait le poids et active la moyenne pondérée. Revenir à « aucune » retire les deux.
5. Pour chacune des quatre colonnes de cases, un bouton coche toutes les mesures, ou les décoche si elles sont déjà toutes cochées. Il n'enregistre rien.
6. Le bouton « Enregistrer » enregistre tout le tableau. La page le réaffiche avec une confirmation, et la recharger ne change rien.

### Cas limites et erreurs

- Si aucune case n'est cochée et qu'aucun poids n'est choisi, alors la mesure n'a pas de résumé, ce qui est permis.
- Si une mesure sert de poids à plusieurs autres, ou si deux mesures se servent de poids l'une à l'autre, alors c'est accepté.
- Si une mesure n'est plus suivie, alors elle reste dans le tableau et dans les listes, car ses valeurs passées gardent leurs résumés.
- Si une mesure a été créée depuis l'ouverture de la page, alors l'enregistrement ne touche pas à ses choix.
- Si un poids envoyé n'existe pas, est de type texte ou est la mesure elle-même, alors rien n'est enregistré. La page réapparaît avec tous les choix faits et un message qui nomme la mesure et la cause.
- Si aucune mesure de type nombre n'existe, alors la page invite à en créer une et mène à la page « Mesures », sans tableau.
- Si je quitte la page avec des choix non enregistrés, alors le navigateur demande une confirmation, comme sur la page « Journée ».
- Si une demande d'enregistrement vient d'un autre site, alors elle est refusée et rien n'est enregistré.

## Hors périmètre

- Calculer et afficher les résumés : spec « Consulter les résumés par semaine, mois et année ».
- Changer le nombre de décimales, le nom, l'unité ou l'ordre d'une mesure, ou cesser de la suivre : specs « Modifier ses mesures et ses groupes » et « Ordonner ses mesures et ses groupes ».
- Refuser la suppression d'une mesure qui sert de poids : spec « Supprimer une mesure ou un groupe ».
- Choisir les résumés dès la création ou l'import d'une mesure.

## Critères d'acceptation

- [x] **CA-1 :** Quand j'ouvre la page depuis « Mesures », alors toutes les mesures de type nombre y sont, dans l'ordre choisi et avec leurs choix enregistrés, et aucune mesure de type texte n'y est.
- [x] **CA-2 :** Quand je change les choix de plusieurs mesures et que j'enregistre une fois, alors une confirmation s'affiche et tous ces choix sont encore là après un redémarrage de Vidimost.
- [x] **CA-3 :** Quand je choisis « essais » comme poids de « score », alors « score » a une moyenne pondérée par « essais » ; quand je reviens à « aucune », alors elle n'a plus ni moyenne pondérée ni poids.
- [x] **CA-4 :** Quand je décoche tous les résumés d'une mesure, alors elle n'en a plus aucun, et ses valeurs quotidiennes ne changent pas.
- [x] **CA-5 :** Quand deux groupes ont chacun une mesure « score », alors la liste des poids permet de les distinguer, et une mesure n'y est jamais proposée pour elle-même.
- [x] **CA-6 :** Quand j'utilise le bouton d'une colonne, alors toutes ses cases sont cochées, ou décochées si elles l'étaient toutes, sans changer les autres colonnes ni rien enregistrer.
- [x] **CA-7 :** Quand un poids est refusé pour l'une des raisons ci-dessus, alors rien n'est enregistré, le message nomme la mesure et la cause, et tous mes choix sont conservés.
- [x] **CA-8 :** Quand une mesure est créée pendant que la page est ouverte, alors enregistrer la page ne change pas ses choix.
- [x] **CA-9 :** Quand aucune mesure de type nombre n'existe, alors la page invite à en créer une.
- [x] **CA-10 :** Quand je quitte la page avec des choix non enregistrés, alors une confirmation m'est demandée ; sans changement, aucune ne l'est.
- [x] **CA-11 :** Quand j'utilise la page au clavier ou avec un lecteur d'écran, alors tout est accessible sans souris, et chaque case et chaque liste annonce sa mesure et son résumé.
- [x] **CA-12 :** Quand une demande d'enregistrement vient d'un autre site, alors elle est refusée et rien n'est enregistré.

## Repères techniques

La table `measure_summary` et la colonne `weight_id` de `measure` existent déjà. La base ne vérifie pas qu'une moyenne pondérée a un poids : c'est au programme de le garantir. Le contrôle se fait côté serveur ; le JavaScript se limite aux boutons de colonne et à la confirmation de sortie (ADR-0005).
