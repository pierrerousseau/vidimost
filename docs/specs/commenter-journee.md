# Spec : Commenter une journée en positif et en négatif

- **Statut :** Implémentée
- **Issue :** à créer
- **Mis à jour le :** 2026-12-31
- **Références :** `EX-02`, `EX-03`, `EX-07` ([PRD](../prd/produit.md)), [ADR-0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md), [dictionnaire de données](../datamodel/dd.md) (`texte-commentaire`, `catégorie-commentaire`, `ordre-commentaire`)
- **Dépend de :** [Saisir et corriger une journée](saisir-journee.md), [Importer l'historique du tableur](importer-historique.md), [Mettre à jour une base existante sans risque](mettre-a-jour-base.md)

## User story

En tant que personne qui suit ses données, je veux séparer le positif et le négatif dans les commentaires d'une journée, afin de distinguer ensuite ce qui a bien ou mal marqué une période.

## Contexte

Une journée a un seul commentaire libre, sans catégorie. L'usage est d'y noter plusieurs éléments séparés par des virgules, comme « Lyon, genou », dont chacun peut être positif ou négatif. Les résumés doivent bientôt réunir les commentaires des journées en deux catégories : il faut d'abord les saisir ainsi et classer ceux qui existent.

## Comportement attendu

1. Une journée a deux listes de commentaires, « Positif » et « Négatif ». Chacune peut être vide ou en contenir plusieurs, dans l'ordre de saisie.
2. La page « Journée » remplace le champ « Commentaire » par un champ par liste, avec un commentaire par ligne. `Entrée` passe à la ligne, donc au commentaire suivant, et `Ctrl+Entrée` enregistre la journée. Une indication près des champs le rappelle.
3. `uv run vidimost update-database` découpe chaque commentaire de journée existant à ses virgules et à ses retours à la ligne, et place tous les éléments dans « Positif ».
4. L'import découpe de la même façon le commentaire d'une journée du tableur, et place aussi ses éléments dans « Positif ».

### Classement de l'historique

Une seule fois, après la mise à jour de la base du développeur, les éléments qui désignent une partie du corps ou une maladie passent dans « Négatif ». Les autres, dont les lieux, restent dans « Positif » : « Lyon, genou » donne « Lyon » en positif et « genou » en négatif. La liste des éléments distincts, avec la catégorie proposée pour chacun, est d'abord présentée au développeur, et rien ne change avant son accord. Il peut changer une catégorie, corriger un texte ou en réunir plusieurs sous un même texte. Ce classement n'est pas une fonction de Vidimost.

### Cas limites et erreurs

- Si une ligne, ou un élément issu du découpage, est vide ou ne contient que des espaces, alors il est ignoré. Les espaces au début et à la fin d'un commentaire sont retirés.
- Si un commentaire figure deux fois dans la même liste d'une journée, alors il n'est gardé qu'une fois.
- Si une virgule est saisie dans la page « Journée », alors elle fait partie du commentaire et ne le découpe pas.
- Si une journée n'a ni valeur ni commentaire, alors elle est supprimée. Un seul commentaire, dans l'une ou l'autre liste, suffit à la garder.
- Si une valeur est refusée, alors rien n'est enregistré et les deux champs gardent leur saisie.
- Si la journée a déjà au moins un commentaire, alors l'import n'en ajoute aucun. Il liste les éléments du tableur absents des deux listes, et ignore ceux qui sont dans l'une d'elles.

## Hors périmètre

- Afficher les commentaires dans « Résumés » : spec « Lire les commentaires des journées dans les résumés » de l'[index](README.md). Un clic sur une période, ou sur une journée dans la vue « Jours », les ouvrira sous sa ligne, datés et séparés en positifs et négatifs. La colonne « Commentaire » disparaîtra.
- Retirer les commentaires de période : cette même spec supprimera leur page, leur import et ceux qui sont enregistrés. D'ici là, ils fonctionnent comme aujourd'hui.
- Deviner la catégorie d'un commentaire à la saisie ou à l'import.

## Critères d'acceptation

- [x] **CA-1 :** Quand j'ouvre une journée, alors elle a un champ « Positif » et un champ « Négatif », avec un commentaire actuel par ligne.
- [x] **CA-2 :** Quand j'écris deux lignes en « Positif » et une en « Négatif », puis que j'enregistre, alors la journée a deux commentaires positifs et un négatif, dans l'ordre de saisie.
- [x] **CA-3 :** Quand j'efface une ligne et que j'enregistre, alors seul ce commentaire disparaît ; quand je la déplace dans l'autre champ, alors il change de catégorie.
- [x] **CA-4 :** Quand une journée sans valeur garde un seul commentaire, positif ou négatif, alors elle existe encore ; quand elle n'en a plus aucun, alors elle est supprimée.
- [x] **CA-5 :** Quand une valeur est refusée, alors rien n'est enregistré et les deux champs gardent leur saisie.
- [x] **CA-6 :** Quand je mets à jour une base dont une journée a le commentaire « Lyon, genou », alors elle a deux commentaires positifs, « Lyon » et « genou », et toutes les autres données sont identiques.
- [x] **CA-7 :** Quand j'importe « Lyon, genou » pour une journée sans commentaire, alors elle a ces deux commentaires en « Positif ».
- [x] **CA-8 :** Quand j'importe « Lyon, genou, pluie » pour une journée qui a « Lyon » en positif et « genou » en négatif, alors ses listes ne changent pas, et seul « pluie » est listé comme non repris.
- [x] **CA-9 :** Quand le classement de l'historique est fait, alors chaque élément est dans la catégorie acceptée par le développeur, seuls les textes qu'il a demandé de corriger ont changé, et aucun élément n'a changé de journée ni disparu.
- [x] **CA-10 :** Quand j'utilise seulement le clavier, alors je peux remplir les deux champs et enregistrer.
- [x] **CA-11 :** Quand une ligne est vide, ou qu'un commentaire est répété dans la même liste, alors il n'y a ni commentaire vide ni doublon après l'enregistrement.

## Repères techniques

La migration et `docs/datamodel/schema.sql` changent ensemble. Les commentaires réels, comme les mots qui servent à les classer, sont des données personnelles : rien de cela n'entre dans le dépôt.
