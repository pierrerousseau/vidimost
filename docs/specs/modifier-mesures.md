# Spec : Modifier ses mesures et ses groupes

- **Statut :** Implémentée
- **Issue :** à créer
- **Mis à jour le :** 2026-12-28
- **Références :** `EX-01` ([PRD](../prd/produit.md)), [ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md), [dictionnaire de données](../datamodel/dd.md)
- **Dépend de :** [Créer ses groupes et ses mesures](creer-mesures.md), [Importer l'historique du tableur](importer-historique.md)

## User story

En tant que personne qui suit ses données, je veux modifier mes mesures et mes groupes, ou cesser de suivre une mesure, afin d'adapter l'outil à mes besoins sans perdre les valeurs déjà saisies.

## Contexte

Un nom, une unité ou un nombre de décimales ne se choisit qu'à la création. Les mesures créées par l'import ont les noms du tableur et n'ont aucune unité, et une mesure abandonnée reste dans la page « Journée ».

## Comportement attendu

1. La page « Mesures » mène à une page « Modifier les mesures ». Son tableau a une ligne par mesure, sous son groupe, dans l'ordre des groupes et des mesures.
2. Le nom de chaque groupe est un champ. Chaque mesure a un champ pour son nom, une liste pour son groupe et une case « Suivie ». Une mesure de type nombre a aussi un champ pour son unité, facultative, et un pour ses décimales. Le type est affiché, sans pouvoir être changé.
3. Le bouton « Enregistrer » enregistre tout le tableau, et la page le réaffiche avec une confirmation.
4. Les autres pages utilisent aussitôt les nouveaux réglages. Aucune valeur saisie, aucun résumé choisi, aucun poids et aucune couleur ne change.
5. Une mesure qui n'est plus suivie disparaît de la page « Journée ». Elle garde ses valeurs, reste dans les autres pages, et peut être suivie de nouveau.
6. Les pages « Modifier les mesures » et « Importer » préviennent que l'import reconnaît une mesure à son groupe et à son nom : si l'un des deux change dans Vidimost, il faut le changer aussi dans le tableur, sinon le prochain import créera la mesure en double.

### Cas limites et erreurs

Les règles de « [Créer ses groupes et ses mesures](creer-mesures.md) » s'appliquent aux noms, aux unités et aux décimales. Si une valeur est refusée, alors rien n'est enregistré, et la page réapparaît avec toute la saisie et un message qui nomme la mesure ou le groupe, le champ et la cause.

- Si deux groupes, ou deux mesures d'un même groupe, ont le même nom après la modification, alors l'enregistrement est refusé.
- Si deux mesures échangent leurs noms, ou si l'une prend un nom que l'autre libère dans le même envoi, alors c'est accepté. Il en va de même pour les groupes.
- Si une mesure change de groupe, alors elle se place à la fin du nouveau. Si plusieurs le font ensemble, elles gardent leur ordre entre elles.
- Si le nombre de décimales baisse, alors seul l'affichage des résultats change : les valeurs restent entières.
- Si plus aucune mesure n'est suivie, alors la page « Journée » se comporte comme lorsqu'aucune mesure n'existe.
- Si une mesure non suivie sert de poids, alors la moyenne pondérée continue de l'utiliser.
- La page suit les règles de « [Choix des résumés](choisir-resumes.md) » pour une mesure créée entre-temps, la sortie avec des changements non enregistrés et une demande venue d'un autre site. Sans mesure ni groupe, elle invite à en créer.

## Hors périmètre

- Changer l'ordre des mesures ou des groupes : spec « Ordonner ses mesures et ses groupes ».
- Supprimer une mesure ou un groupe, et donc changer un type : spec « Supprimer une mesure ou un groupe ».
- Faire retrouver par l'import une mesure renommée.

## Critères d'acceptation

- [x] **CA-1 :** Quand j'ouvre la page depuis « Mesures », alors tous les groupes et toutes les mesures y sont, avec leurs réglages enregistrés, et une mesure de type texte n'a ni unité ni décimales.
- [x] **CA-2 :** Quand je change plusieurs mesures et le nom d'un groupe, puis que j'enregistre une fois, alors une confirmation s'affiche, et ces changements sont encore là après un redémarrage.
- [x] **CA-3 :** Quand je change le nom, le groupe, l'unité ou les décimales d'une mesure, alors les autres pages montrent le nouveau réglage, et ses valeurs, ses résumés, son poids et ses couleurs sont inchangés.
- [x] **CA-4 :** Quand je cesse de suivre une mesure, alors elle n'est plus dans la page « Journée », enregistrer une journée ne touche pas à ses valeurs, et elle reste dans « Résumés », « Évolution » et les pages de choix.
- [x] **CA-5 :** Quand je suis de nouveau une mesure, alors elle revient dans la page « Journée », à sa place, avec ses anciennes valeurs.
- [x] **CA-6 :** Quand une mesure change de groupe, alors elle est la dernière du nouveau, et l'ordre des autres ne change pas.
- [x] **CA-7 :** Quand deux mesures d'un groupe, ou deux groupes, échangent leurs noms en un seul envoi, alors l'échange est enregistré.
- [x] **CA-8 :** Quand une valeur est refusée, y compris un nom en double causé par un changement de groupe, alors rien n'est enregistré, le message nomme l'élément, le champ et la cause, et ma saisie est conservée.
- [x] **CA-9 :** Quand je passe une mesure de 2 à 0 décimale, puis de nouveau à 2, alors ses résultats s'affichent comme au départ.
- [x] **CA-10 :** Quand plus aucune mesure n'est suivie, alors la page « Journée » s'affiche sans erreur et mène à la page « Mesures ».
- [x] **CA-11 :** Quand j'ouvre « Modifier les mesures » ou « Importer », alors l'avertissement sur les noms du tableur y est.
- [x] **CA-12 :** Quand une mesure est créée pendant que la page est ouverte, qu'une demande vient d'un autre site ou que je quitte la page avec des changements non enregistrés, alors la page se comporte comme « Choix des résumés ».
- [x] **CA-13 :** Quand j'utilise la page au clavier ou avec un lecteur d'écran, alors tout est accessible, et chaque champ annonce sa mesure ou son groupe et ce qu'il règle.

## Repères techniques

Le modèle de données suffit : aucune mise à jour de la base n'est nécessaire. La base interdit deux noms égaux à chaque instant, et pas seulement à la fin de l'enregistrement, ce qui compte pour un échange de noms.
