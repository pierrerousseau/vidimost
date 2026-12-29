# Spec : Ordonner ses mesures et ses groupes

- **Statut :** Implémentée
- **Issue :** à créer
- **Mis à jour le :** 2026-12-29
- **Références :** `EX-01` ([PRD](../prd/produit.md)), [ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md), [dictionnaire de données](../datamodel/dd.md) (`ordre-groupe`, `ordre-mesure`)
- **Dépend de :** [Modifier ses mesures et ses groupes](modifier-mesures.md)

## User story

En tant que personne qui suit ses données, je veux choisir l'ordre de mes groupes et de mes mesures, afin de saisir et de lire mes données dans l'ordre qui me convient.

## Contexte

Toutes les pages suivent déjà l'ordre enregistré, mais cet ordre est celui de la création ou du tableur importé. Rien ne permet de le changer, et une mesure ajoutée ou déplacée dans un autre groupe se retrouve toujours à la fin.

## Comportement attendu

1. Dans la page « Modifier les mesures », chaque groupe et chaque mesure a un bouton « Monter » et un bouton « Descendre ».
2. Un appui déplace aussitôt la ligne d'une place à l'écran. Le curseur reste sur la ligne déplacée, ce qui permet d'appuyer plusieurs fois de suite.
3. Un groupe se déplace avec toutes ses mesures. Une mesure se déplace seulement dans son groupe.
4. Rien n'est enregistré avant « Enregistrer », qui enregistre l'ordre avec les autres réglages du tableau.
5. Toutes les autres pages suivent aussitôt le nouvel ordre. Aucune valeur saisie ni aucun autre réglage ne change.

### Cas limites et erreurs

- Si un groupe ou une mesure est déjà en premier, alors « Monter » est inactif. Il en va de même pour « Descendre » en dernier.
- Si une saisie est en cours dans le tableau, alors déplacer une ligne ne la perd pas.
- Si une valeur est refusée, alors rien n'est enregistré, et la page réapparaît avec l'ordre choisi et le reste de la saisie.
- Si une mesure change de groupe dans le même envoi, alors elle se place à la fin du nouveau, quelle que soit sa place dans l'ancien. Si plusieurs le font ensemble, elles gardent entre elles l'ordre affiché.
- Si un groupe ou une mesure est créé entre-temps, dans une autre page ou par un import, alors il se place à la fin.
- Si une mesure n'est pas suivie, alors elle garde sa place dans le tableau. Passer devant elle ne change rien dans la page « Journée ».
- Si je quitte la page avec un ordre changé et non enregistré, alors elle demande une confirmation. Si j'ai remis l'ordre de départ, elle n'en demande pas.

## Hors périmètre

- Déplacer une ligne en la glissant à la souris, ou en tapant un numéro de place.
- Faire passer une mesure d'un groupe à l'autre avec les boutons : la liste « Groupe » le permet déjà.
- Ranger les mesures automatiquement, par exemple par nom.

## Critères d'acceptation

- [x] **CA-1 :** Quand j'appuie sur « Monter » ou « Descendre », alors la mesure change de place avec sa voisine du même groupe, ou le groupe avec le groupe voisin et toutes leurs mesures, sans que rien ne soit encore enregistré.
- [x] **CA-2 :** Quand j'enregistre un nouvel ordre, alors une confirmation s'affiche, et cet ordre est encore là après un redémarrage.
- [x] **CA-3 :** Quand un nouvel ordre est enregistré, alors « Journée », « Résumés », « Évolution », « Mesures » et les pages de choix le suivent, et les valeurs et les autres réglages sont inchangés.
- [x] **CA-4 :** Quand un groupe ou une mesure est en premier ou en dernier, alors le bouton qui l'en ferait sortir est inactif, y compris juste après un déplacement.
- [x] **CA-5 :** Quand je tape une valeur, que je déplace sa ligne, puis que j'enregistre, alors la valeur et l'ordre sont enregistrés ensemble.
- [x] **CA-6 :** Quand une valeur est refusée, alors rien n'est enregistré, et la page garde l'ordre choisi et toute la saisie.
- [x] **CA-7 :** Quand une mesure déplacée change aussi de groupe, alors elle est la dernière du nouveau.
- [x] **CA-8 :** Quand un groupe ou une mesure est créé pendant que la page est ouverte, alors l'enregistrement réussit, et le nouvel élément est à la fin.
- [x] **CA-9 :** Quand je quitte la page avec un ordre non enregistré, alors une confirmation est demandée ; elle ne l'est pas si l'ordre est revenu à celui de départ.
- [x] **CA-10 :** Quand j'utilise seulement le clavier, alors je peux déplacer une ligne de plusieurs places sans avoir à la retrouver, y compris quand elle atteint le début ou la fin.
- [x] **CA-11 :** Quand j'utilise un lecteur d'écran, alors chaque bouton annonce son groupe ou sa mesure, et chaque déplacement annonce la nouvelle place, comme « place 2 sur 8 ».

## Repères techniques

Le modèle de données suffit : aucune mise à jour de la base n'est nécessaire. Le déplacement à l'écran demande un peu de JavaScript, mais l'ordre reçu est contrôlé par le serveur (ADR-0005).
