# Spec : Supprimer une mesure ou un groupe

- **Statut :** Contrôlée
- **Issue :** à créer
- **Mis à jour le :** 2026-12-29
- **Références :** `EX-01` ([PRD](../prd/produit.md)), [ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md), [dictionnaire de données](../datamodel/dd.md) (`nombre-valeurs`)
- **Dépend de :** [Créer ses groupes et ses mesures](creer-mesures.md), [Choisir les résumés d'une mesure](choisir-resumes.md)

## User story

En tant que personne qui suit ses données, je veux supprimer une mesure ou un groupe vide, afin de retirer ce que je ne veux pas garder sans effacer de valeurs par mégarde.

## Contexte

Une mesure peut être modifiée ou ne plus être suivie, mais elle reste dans les autres pages. Une mesure créée par erreur ou avec le mauvais type ne peut donc pas être retirée, et un groupe vidé de ses mesures non plus.

## Comportement attendu

1. Dans la page « Mesures », chaque mesure et chaque groupe vide a un lien « Supprimer ». Un groupe qui réunit des mesures n'en a pas.
2. Le lien mène à une page de confirmation, qui n'efface encore rien. Elle nomme l'élément et propose de revenir à « Mesures ».
3. Pour une mesure, elle indique le nombre de valeurs qui seront effacées et les dates de la première et de la dernière. Elle prévient que c'est définitif, et que la mesure reviendra au prochain import si elle est encore dans le tableur. Elle rappelle qu'on peut cesser de suivre la mesure pour garder ses valeurs.
4. Le bouton dit ce qu'il efface, par exemple « Supprimer la mesure et ses 1 105 valeurs ».
5. Supprimer une mesure efface aussi ses résumés choisis, ses couleurs et ses seuils. La page « Mesures » réapparaît avec un message qui nomme l'élément supprimé.

### Cas limites et erreurs

- Si la mesure sert de poids, alors elle ne peut pas être supprimée. La page nomme les mesures qui l'utilisent et mène à « Choix des résumés ».
- Si la mesure n'a aucune valeur, alors la page le dit, et le bouton est « Supprimer la mesure ».
- Si une journée n'a plus ni valeur ni commentaire après la suppression, alors elle disparaît, comme lorsqu'on la vide à la main.
- Si le nombre de valeurs a changé depuis l'affichage de la confirmation, alors rien n'est effacé, et la confirmation est redemandée avec le nouveau nombre.
- Si le groupe a reçu une mesure entre-temps, alors il n'est pas supprimé, et un message le dit.
- Si l'élément est déjà supprimé, alors la page le dit et mène à « Mesures ».
- Si une page ouverte avant la suppression est enregistrée ensuite, alors ce qui concerne la mesure supprimée est ignoré, et le reste est enregistré.
- Si cette page est « Choix des résumés » et désigne encore la mesure supprimée comme poids, alors rien n'est enregistré. La page garde la saisie et demande un autre poids, pour ne pas retirer une moyenne pondérée sans le dire.

## Hors périmètre

- Copier la base avant d'effacer, ou annuler une suppression.
- Supprimer plusieurs mesures à la fois, ou un groupe avec ses mesures.
- Empêcher un import de recréer une mesure supprimée.
- Le commentaire d'une période qui n'a plus aucune journée : spec « Commenter une période ».

## Critères d'acceptation

- [x] **CA-1 :** Quand j'ouvre « Mesures », alors chaque mesure et chaque groupe vide a un lien « Supprimer », et les autres groupes n'en ont pas.
- [x] **CA-2 :** Quand je suis ce lien pour une mesure, alors la page indique son groupe, son nom, le nombre exact de ses valeurs et leurs première et dernière dates, sans que rien ne soit effacé.
- [x] **CA-3 :** Quand je confirme, alors la mesure et ses valeurs ne sont plus dans aucune page, un message la nomme, et les valeurs et les réglages des autres mesures sont inchangés.
- [x] **CA-4 :** Quand une mesure sert de poids, alors elle n'est pas supprimée, même par une demande envoyée sans passer par la page, et les mesures qui l'utilisent sont nommées.
- [x] **CA-5 :** Quand une journée n'avait de valeur que pour la mesure supprimée, alors elle disparaît si elle n'a pas de commentaire, et reste sinon.
- [x] **CA-6 :** Quand le nombre de valeurs a changé depuis l'affichage de la confirmation, alors rien n'est effacé, et la page montre le nouveau nombre.
- [x] **CA-7 :** Quand je supprime un groupe vide, alors il disparaît de toutes les pages. S'il a reçu une mesure entre-temps, il reste, et un message le dit.
- [x] **CA-8 :** Quand l'élément est déjà supprimé, alors la page le dit, sans erreur technique.
- [x] **CA-9 :** Quand j'ai supprimé une mesure, alors je peux en créer une autre du même nom, dans le même groupe et avec un autre type. Elle n'a aucune valeur.
- [x] **CA-10 :** Quand j'enregistre une page « Journée » ouverte avant la suppression, alors les valeurs des autres mesures sont enregistrées.
- [x] **CA-11 :** Quand la demande vient d'un autre site, alors rien n'est supprimé.
- [x] **CA-12 :** Quand j'utilise seulement le clavier ou un lecteur d'écran, alors je peux tout faire, et chaque lien « Supprimer » annonce sa mesure ou son groupe.

## Repères techniques

Le modèle de données suffit : la base efface déjà les valeurs et les résumés avec la mesure, et refuse la suppression d'un poids ou d'un groupe rempli. La suppression entière réussit ou échoue d'un bloc.
