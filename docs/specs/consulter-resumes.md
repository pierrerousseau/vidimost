# Spec : Consulter les résumés par semaine, mois et année

- **Statut :** Implémentée
- **Issue :** à créer
- **Mis à jour le :** 2026-12-27
- **Références :** `EX-03` (résumés justes après une correction), `EX-04`, `EX-05`, `EX-08` ([PRD](../prd/produit.md)), [ADR-0005](../adr/0005-ecrire-l-interface-en-html-avec-peu-de-javascript.md), [ADR-0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md), [dictionnaire de données](../datamodel/dd.md)
- **Dépend de :** [Saisir et corriger une journée](saisir-journee.md), [Choisir les résumés d'une mesure](choisir-resumes.md)

## User story

En tant que personne qui suit ses données, je veux que les résumés se construisent seuls, afin de ne plus écrire de formules.

## Contexte

Vidimost conserve les journées et les résumés choisis pour chaque mesure, mais ne calcule encore rien. Dans le tableur, chaque nouvelle période demande une ligne de formules, source d'erreurs que rien ne signale.

## Comportement attendu

1. L'accueil a un lien vers la page « Résumés », qui s'ouvre sur les semaines. Des liens mènent aux mois et aux années.
2. La page présente un seul tableau, avec une ligne par période, de la plus récente à la plus ancienne. Une période y figure dès qu'une de ses journées est enregistrée.
3. Une période est nommée `2026-S11`, `2026-03` ou `2026`. Une semaine indique aussi ses dates, car sa numérotation (`EX-04`) diffère de celle du tableur. Une période qui finit aujourd'hui ou plus tard porte la mention « incomplète ».
4. Le tableau a une colonne par résumé choisi, dans l'ordre des groupes et des mesures, puis dans celui de la page « Choix des résumés ». Les titres donnent le groupe, la mesure avec son unité, et le résumé. Une mesure sans résumé choisi n'y figure pas.
5. Quand le tableau défile, les titres des colonnes et le nom des périodes restent visibles.
6. Les résumés sont calculés à chaque affichage, selon les formules du dictionnaire de données : une valeur corrigée ou un réglage changé s'applique à toutes les périodes, sans autre action.

Un résultat s'affiche avec une virgule et exactement le nombre de décimales de la mesure. L'arrondi se fait à l'affichage seulement et, comme dans le tableur, une moitié s'éloigne de zéro : 1,15 donne 1,2 et -1,15 donne -1,2. Une progression positive porte le signe `+`.

### Cas limites et erreurs

- Si un résumé n'a pas de résultat, alors sa case contient un tiret (`–`), et non zéro. C'est le cas d'une mesure sans valeur dans la période, d'une somme de poids nulle, ou d'une progression sans valeur antérieure.
- Si la dernière valeur connue avant une période date de bien plus tôt, alors la progression la prend quand même comme départ.
- Si une valeur n'a pas de poids le même jour, ou l'inverse, alors ce jour est ignoré dans la moyenne pondérée.
- Si une journée n'a qu'un commentaire, alors ses périodes figurent dans le tableau, sans résultat.
- Si une mesure n'est plus suivie, alors ses résumés restent affichés.
- Si un résultat s'arrondit à zéro, alors il s'affiche sans signe.
- Si aucun résumé n'est choisi, alors la page invite à en choisir et mène à « Choix des résumés ».
- Si aucune journée n'est enregistrée, alors la page invite à en saisir une ou à importer un tableur.

## Hors périmètre

- Comparer les résumés avec ceux du tableur (`EX-07`) : vérification faite une fois, dont le résultat est dans le [plan](../plans/consulter-resumes.md).
- Afficher ou écrire le commentaire d'une période (`EX-09`), et les graphiques (`EX-06`) : specs suivantes de l'[index](README.md).
- Filtrer les colonnes ou les périodes, trier le tableau ou l'exporter.

## Critères d'acceptation

- [x] **CA-1 :** Quand j'ouvre la page depuis l'accueil, alors les semaines s'affichent de la plus récente à la plus ancienne, et je peux passer aux mois et aux années.
- [x] **CA-2 :** Quand j'enregistre la première journée d'une période, alors sa semaine, son mois et son année ont chacun une ligne ; une période sans journée enregistrée n'en a pas.
- [x] **CA-3 :** Quand des journées vont du 30 décembre 2024 au 5 janvier 2025, alors elles sont toutes dans la semaine `2025-S01`, mais réparties entre les mois `2024-12` et `2025-01` et entre les années `2024` et `2025`.
- [x] **CA-4 :** Quand une mesure vaut 1, rien, puis 4 sur trois jours d'une semaine, alors sa moyenne est 2,5, son minimum 1 et son maximum 4, avec le nombre de décimales choisi.
- [x] **CA-5 :** Quand une mesure vaut 10 avec un poids de 1, puis 20 avec un poids de 3, alors sa moyenne pondérée est 17,5 ; un jour où la valeur ou le poids manque ne la change pas.
- [x] **CA-6 :** Quand la dernière valeur avant une période est 1 200 et la dernière de la période 1 230, alors la progression est `+30`, même si plusieurs périodes sans valeur les séparent.
- [x] **CA-7 :** Quand un résumé n'a pas de résultat pour l'une des raisons ci-dessus, alors sa case contient un tiret, sans erreur.
- [x] **CA-8 :** Quand la moyenne de 1,1 et 1,2 s'affiche avec une décimale, alors elle vaut 1,2 ; avec trois décimales, elle s'affiche `1,150`.
- [x] **CA-9 :** Quand je corrige une journée passée ou que je change les résumés d'une mesure, alors le tableau est juste dès son affichage suivant.
- [x] **CA-10 :** Quand une période finit aujourd'hui ou plus tard, alors elle est signalée comme incomplète, et les autres non.
- [x] **CA-11 :** Quand des mesures de deux groupes portent le même nom, alors les titres permettent de les distinguer ; une mesure de type texte ou sans résumé choisi n'a pas de colonne.
- [x] **CA-12 :** Quand je fais défiler le tableau, à la souris ou au clavier, alors les titres des colonnes et le nom des périodes restent visibles, et un lecteur d'écran peut associer chaque résultat à sa période, sa mesure et son résumé.
- [x] **CA-13 :** Quand aucun résumé n'est choisi ou qu'aucune journée n'est enregistrée, alors la page dit quoi faire et y mène.
- [x] **CA-14 :** Quand la base contient trois ans de journées et 50 mesures à trois résumés, alors la page des semaines s'affiche en moins de 2 secondes sur la machine du développeur.

## Repères techniques

Aucune table à ajouter : les résumés ne sont pas stockés (dictionnaire de données). La numérotation des semaines suit ISO 8601, alors que l'import des commentaires suit celle du tableur.
