# Spec : Lire les commentaires des journées dans les résumés

- **Statut :** Implémentée
- **Issue :** à créer
- **Mis à jour le :** 2026-12-31
- **Références :** `EX-11`, `EX-07`, `EX-09` (retirée) ([PRD](../prd/produit.md)), [ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md), [dictionnaire de données](../datamodel/dd.md) (`commentaires-période`), [modèle physique](../datamodel/mpd.md) (« Évolution à appliquer »)
- **Dépend de :** [Commenter une journée en positif et en négatif](commenter-journee.md), [Commenter une période](commenter-periode.md), [Consulter les valeurs jour par jour, une année à la fois](consulter-jours.md)

## User story

En tant que personne qui suit ses données, je veux retrouver dans les résumés les commentaires positifs et négatifs des journées, afin de comprendre les résultats d'une période sans surcharger le tableau.

## Contexte

Les commentaires d'une journée sont séparés en positifs et négatifs, mais ne se lisent que sur sa page. Les résumés montrent à la place un commentaire écrit à part pour chaque période, que le PRD abandonne. Une année peut réunir plusieurs centaines de commentaires, pour une vingtaine de textes différents : les mêmes reviennent souvent.

## Comportement attendu

1. Dans les quatre vues de « Résumés », chaque ligne dont les journées ont des commentaires porte un bouton à côté de son nom. Il indique le nombre de commentaires positifs et négatifs, comme « +3 −12 ». Tout est masqué à l'ouverture.
2. Un clic sur ce bouton affiche les commentaires sous la ligne, en deux listes, « Positif » et « Négatif ». Un second clic les masque. Plusieurs lignes peuvent être ouvertes à la fois.
3. Pour une semaine, un mois ou une année, un même texte n'apparaît qu'une fois par liste, avec son nombre de journées. Les plus fréquents viennent d'abord, puis les plus récents.
4. Chaque texte est suivi des dates de ses journées, de la plus récente à la plus ancienne. Chaque date mène à la page « Journée ». Au-delà de 7 dates, elles sont masquées et un clic sur le texte les affiche.
5. Dans la vue « Jours », les commentaires suivent l'ordre de saisie, sans nombre ni date : la date de la ligne mène déjà à la journée.
6. Les commentaires de période disparaissent : la colonne « Commentaire », la page qui permet de les écrire et le lien qui y mène. `uv run vidimost update-database` efface ceux qui sont enregistrés ; la copie faite par cette commande les contient encore.
7. L'import ne lit plus que l'onglet `jours`. Les onglets `semaines` et `mois` ne sont plus exigés, et sont ignorés s'ils existent.

### Cas limites et erreurs

- Si une ligne n'a aucun commentaire, alors elle n'a pas de bouton. Si une seule des deux listes est vide, alors elle n'est pas affichée.
- Si une semaine est à cheval sur deux années, alors elle réunit les commentaires de ses sept jours, même hors de l'année affichée.
- Si une période est en cours, alors elle réunit les commentaires déjà enregistrés.
- Si deux textes diffèrent, même d'une majuscule ou d'un accent, alors ils restent séparés.
- Si un même texte est positif un jour et négatif un autre, alors il figure dans les deux listes.
- Si une vue n'a pas de tableau, faute de résumé choisi ou de mesure de type nombre, alors elle n'a pas de commentaires non plus.
- Si la page est rechargée, alors tout est de nouveau masqué.

## Hors périmètre

- Écrire ou corriger un commentaire depuis « Résumés » : cela se fait sur la page « Journée ».
- Chercher ou filtrer des commentaires, ou les afficher sur la page « Évolution ».
- Réunir des textes proches ou mal orthographiés.

## Critères d'acceptation

- [x] **CA-1 :** Quand j'ouvre une des quatre vues, alors aucun commentaire n'est visible, et seules les lignes qui en ont portent un bouton, avec leurs nombres exacts.
- [x] **CA-2 :** Quand je clique sur le bouton d'une semaine, d'un mois ou d'une année, alors les commentaires de toutes ses journées, et d'elles seules, s'affichent sous sa ligne, positifs et négatifs séparés ; un second clic les masque.
- [x] **CA-3 :** Quand « genou » est négatif trois jours d'une semaine et « pluie » un seul, alors « genou » apparaît une fois, avant « pluie », avec le nombre 3 et ses trois dates.
- [x] **CA-4 :** Quand un texte revient sur 7 journées, alors ses dates sont visibles ; sur 8, elles s'affichent au clic.
- [x] **CA-5 :** Quand je clique sur une date, alors la page « Journée » s'ouvre à cette date ; après une correction, les résumés montrent le nouveau commentaire.
- [x] **CA-6 :** Quand j'ouvre une journée dans la vue « Jours », alors ses commentaires s'affichent sous sa ligne, dans l'ordre de saisie.
- [x] **CA-7 :** Quand une semaine couvre décembre et janvier, alors ses commentaires sont ceux de ses sept jours, alors que chaque mois et chaque année n'a que les siens.
- [x] **CA-8 :** Quand un commentaire contient des caractères comme `<` et `"`, alors il est affiché tel qu'il a été tapé.
- [x] **CA-9 :** Quand j'utilise seulement le clavier, alors je peux ouvrir et masquer les commentaires et suivre une date. Le bouton annonce sa période et son état, ouvert ou fermé.
- [x] **CA-10 :** Quand des lignes sont ouvertes, alors les titres et la colonne des périodes restent visibles pendant le défilement, et le contour de la ligne et de la colonne sous la souris reste juste.
- [x] **CA-11 :** Quand je mets à jour une base qui a des commentaires de période, alors ils n'y sont plus, la copie les contient, et toutes les autres données sont identiques.
- [x] **CA-12 :** Quand j'importe un tableur, avec ou sans onglets `semaines` et `mois`, alors ses journées sont importées de la même façon et rien ne vient de ces onglets.
- [x] **CA-13 :** Quand la vue « Jours » affiche une année complète dont chaque journée a cinq commentaires, ou la vue « Années » trois années semblables, alors la page s'affiche en moins de 2 secondes sur la machine du développeur.

## Repères techniques

La migration et `docs/datamodel/schema.sql` changent ensemble. Les exemples et les tests n'utilisent que des commentaires fictifs, car le dépôt est public.
Ce travail ajoute un renvoi vers les nouvelles specs dans celles qu'elles contredisent : [Saisir et corriger une journée](saisir-journee.md), [Importer l'historique du tableur](importer-historique.md) et [Commenter une période](commenter-periode.md).
