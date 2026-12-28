# Spec : Consulter les valeurs jour par jour, une année à la fois

- **Statut :** Contrôlée
- **Issue :** à créer
- **Mis à jour le :** 2026-12-27
- **Références :** `EX-02`, `EX-03` (consultation des journées, [PRD](../prd/produit.md)), [dictionnaire de données](../datamodel/dd.md)
- **Dépend de :** [Consulter les résumés par semaine, mois et année](consulter-resumes.md)

## User story

En tant que personne qui suit ses données, je veux voir mes valeurs jour par jour dans un même tableau, afin de comparer des journées sans les ouvrir une par une.

## Contexte

La page « Résumés » montre les semaines, les mois et les années. Pour revoir les valeurs quotidiennes, il faut ouvrir chaque journée, alors que le tableur les présente toutes ensemble. Trois ans de journées font environ 1 100 lignes : une seule année est donc affichée à la fois.

## Comportement attendu

1. La page « Résumés » propose une vue « Jours », avant « Semaines ». Elle s'ouvre toujours sur les semaines.
2. La vue « Jours » affiche une année civile, la plus récente d'abord. Des liens mènent aux autres années qui ont au moins une journée enregistrée, et l'année affichée est mise en évidence.
3. Le tableau a une ligne par journée enregistrée de cette année, de la plus récente à la plus ancienne. Une ligne porte la date et le jour de la semaine, comme `2026-03-14` et « samedi ». La date mène à la page « Journée », pour corriger une valeur.
4. Le tableau a une colonne par mesure de type nombre, dans l'ordre des groupes et des mesures, même si elle n'a aucun résumé choisi ou n'est plus suivie. Les titres donnent le groupe, puis la mesure avec son unité.
5. Une valeur s'affiche telle que saisie, avec une virgule et sans arrondi.
6. Les titres des colonnes et les dates restent visibles quand le tableau défile, comme dans les autres vues.

### Cas limites et erreurs

- Si une mesure n'a pas de valeur ce jour-là, alors sa case contient un tiret (`–`), et non zéro.
- Si une journée n'a qu'un commentaire, alors elle a une ligne, sans valeur.
- Si une journée n'est pas enregistrée, alors elle n'a pas de ligne.
- Si l'année demandée n'a aucune journée, alors un message le dit et les autres années restent proposées.
- Si aucune journée n'est enregistrée, alors la page invite à en saisir une ou à importer un tableur, comme dans les autres vues.
- Si aucune mesure de type nombre n'existe, alors la page invite à en créer une.

## Hors périmètre

- Saisir ou modifier une valeur dans le tableau : cela se fait sur la page « Journée » (ADR-0005).
- Les mesures de type texte et le commentaire de la journée.
- Limiter les semaines à une année : c'est fait par le `CA-16` de [Colorer les valeurs hautes et basses](colorer-valeurs.md).
- Filtrer les colonnes, trier le tableau, l'exporter ou choisir des dates libres.

## Critères d'acceptation

- [x] **CA-1 :** Quand j'ouvre « Résumés », alors les semaines s'affichent, et un lien « Jours » mène à l'année la plus récente qui a une journée.
- [x] **CA-2 :** Quand des journées sont enregistrées du 30 décembre 2024 au 5 janvier 2025, alors celles de décembre ne sont que dans l'année 2024 et celles de janvier que dans l'année 2025.
- [x] **CA-3 :** Quand j'affiche une année, alors chaque journée enregistrée y a une seule ligne, de la plus récente à la plus ancienne, et les années proposées sont exactement celles qui ont une journée.
- [x] **CA-4 :** Quand une mesure vaut 7,25 un jour, 0 le lendemain et rien le surlendemain, alors ses cases contiennent `7,25`, `0` et `–`, quel que soit son nombre de décimales.
- [x] **CA-5 :** Quand une mesure de type nombre n'a aucun résumé choisi ou n'est plus suivie, alors elle a une colonne ; une mesure de type texte n'en a pas.
- [x] **CA-6 :** Quand je clique sur une date, alors la page « Journée » s'ouvre à cette date ; après une correction, le tableau montre la nouvelle valeur.
- [x] **CA-7 :** Quand je fais défiler le tableau, alors les titres et les dates restent visibles, et un lecteur d'écran peut associer chaque valeur à sa date et à sa mesure.
- [x] **CA-8 :** Quand l'année, les journées ou les mesures de type nombre manquent, alors la page affiche le message prévu, sans erreur.
- [x] **CA-9 :** Quand une année complète a 50 mesures, alors elle s'affiche en moins de 2 secondes sur la machine du développeur.

## Repères techniques

Aucune donnée à ajouter. Les colonnes diffèrent des autres vues : sur une journée, la moyenne, le minimum et le maximum sont la valeur elle-même.
