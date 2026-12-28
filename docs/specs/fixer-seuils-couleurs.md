# Spec : Fixer les seuils des couleurs

- **Statut :** Implémentée
- **Issue :** à créer
- **Mis à jour le :** 2026-12-28
- **Références :** `EX-10` ([PRD](../prd/produit.md)), [dictionnaire de données](../datamodel/dd.md)
- **Dépend de :** [Colorer les valeurs hautes et basses](colorer-valeurs.md)

## User story

En tant que personne qui suit ses données, je veux fixer par des nombres la valeur basse, le milieu et la valeur haute d'une mesure, afin que ses couleurs suivent mes objectifs et ne pâlissent pas à cause d'une valeur exceptionnelle.

## Contexte

Les couleurs suivent aujourd'hui tout l'historique d'une mesure : sa plus petite valeur, sa médiane et sa plus grande. Une seule valeur exceptionnelle rend donc les autres plus pâles, et rien ne permet de dire qu'une nuit de 8 heures est déjà une bonne nuit. La base peut enregistrer ces nombres, mais aucune page ne les demande.

## Comportement attendu

1. Dans la page « Choix des couleurs », chaque liste est suivie d'un champ facultatif : le nombre qui a la couleur basse la plus marquée, celui du milieu, et celui qui a la couleur haute la plus marquée.
2. Un nombre s'écrit comme dans la page « [Journée](saisir-journee.md) » : virgule ou point, signe moins facultatif, 15 chiffres au plus. Il est réaffiché avec une virgule, sans arrondi.
3. Un champ vide garde le calcul automatique. La page indique alors le nombre utilisé, comme « auto : 4,2 ».
4. Le bouton « Enregistrer » enregistre les couleurs et les nombres de tout le tableau. Vider un champ puis enregistrer rend la mesure au calcul automatique.
5. Les vues « Jours », « Semaines », « Mois » et « Années » suivent les nombres fixés. Au-delà d'un extrême fixé, une case garde la teinte la plus marquée.

### Cas limites et erreurs

- Si un seul nombre est fixé, alors les deux autres restent automatiques.
- Si la médiane n'est pas entre les deux extrêmes, alors le milieu automatique est leur moyenne : avec 6 et 9 fixés et une médiane de 5, le milieu est 7,5.
- Si un extrême fixé est au-delà de toutes les valeurs, alors il est respecté : avec des valeurs basses fixées à 100 et des valeurs de 80 au plus, toutes les cases ont la teinte basse la plus marquée. L'inverse vaut pour les valeurs hautes.
- Si les nombres fixés d'une mesure ne vont pas en croissant, ou si deux sont égaux, alors rien n'est enregistré. La page réapparaît avec toute la saisie et un message qui nomme la mesure.
- Si un nombre est mal écrit, comme `12;5`, ou dépasse 15 chiffres, alors le refus est le même, et le message nomme aussi la position.
- Si un nombre est fixé sans couleur, alors il est enregistré, et sert dès qu'une couleur est choisie.
- Si une mesure n'a aucune valeur, alors un tiret remplace le nombre automatique, et les champs restent utilisables.
- Les progressions ne suivent jamais ces nombres : leur échelle reste automatique, avec zéro au milieu.
- La page garde ses règles pour une mesure créée entre-temps, la sortie avec des choix non enregistrés et une demande venue d'un autre site.

## Hors périmètre

- Reprendre les nombres des règles du tableur : spec « Reprendre les couleurs du tableur ».
- Fixer l'échelle des progressions, ou des nombres différents selon la période ou le résumé.

## Critères d'acceptation

- [x] **CA-1 :** Quand je fixe des nombres pour plusieurs mesures et que j'enregistre une fois, alors une confirmation s'affiche, et ils sont encore là, sans arrondi, après un redémarrage.
- [x] **CA-2 :** Quand une mesure va de rouge à vert avec 6, 7 et 8 fixés, alors 6 et 4 ont la teinte extrême rouge, 7 est blanc, 7,5 est à mi-chemin entre blanc et vert, et 8 et 12 ont la teinte extrême verte.
- [x] **CA-3 :** Quand les trois nombres sont fixés et qu'une valeur exceptionnelle est ajoutée, alors les autres cases gardent leur nuance.
- [x] **CA-4 :** Quand un seul nombre est fixé, ou que la médiane n'est pas entre les extrêmes, alors les autres nombres suivent les règles ci-dessus.
- [x] **CA-5 :** Quand un extrême fixé est au-delà de toutes les valeurs, alors toutes les cases ont la teinte la plus marquée de ce côté.
- [x] **CA-6 :** Quand un champ est vide, alors la page montre le nombre automatique utilisé, ou un tiret si la mesure n'a aucune valeur.
- [x] **CA-7 :** Quand je vide un champ et que j'enregistre, alors la mesure suit de nouveau son historique à cette position.
- [x] **CA-8 :** Quand un nombre est mal écrit, trop long ou mal ordonné, alors rien n'est enregistré, un message nomme la mesure, et toute ma saisie est conservée, couleurs comprises.
- [x] **CA-9 :** Quand des nombres sont fixés, alors les progressions gardent exactement leurs nuances, et un même nombre a la même nuance dans les quatre vues.
- [x] **CA-10 :** Quand j'utilise la page au clavier ou avec un lecteur d'écran, alors tout est accessible, et chaque champ annonce sa mesure, sa position et son nombre automatique.
- [x] **CA-11 :** Quand une mesure est créée entre-temps, que la demande vient d'un autre site ou que je quitte la page avec un nombre non enregistré, alors la page se comporte comme aujourd'hui.
- [x] **CA-12 :** Quand la base contient trois ans de journées et 50 mesures, alors la page de choix et les quatre vues s'affichent en moins de 2 secondes.

## Repères techniques

Les trois colonnes de seuils et leurs contrôles existent déjà dans `measure` : aucune mise à jour de la base n'est nécessaire. La règle de l'échelle est `échelle-mesure`, dans le dictionnaire de données.
