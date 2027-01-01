# Modèle conceptuel de données

Statut : validé · Mis à jour le 2027-01-01

S'appuie sur le [MCC](mcc.md) et le [dictionnaire de données](dd.md).

## Diagramme

L'identifiant de chaque entité est précédé de ◆. Les cardinalités se lisent du côté de l'entité : une mesure appartient à un groupe et un seul (1,1), un groupe réunit zéro, une ou plusieurs mesures (0,n).

```mermaid
flowchart LR
    GROUPE["<b>Groupe</b><br/>◆ id-groupe<br/>nom-groupe<br/>ordre-groupe"]
    MESURE["<b>Mesure</b><br/>◆ id-mesure<br/>nom-mesure<br/>ordre-mesure<br/>mesure-suivie<br/>type-mesure<br/>unité-mesure<br/>nombre-décimales<br/>couleur-basse<br/>couleur-milieu<br/>couleur-haute<br/>seuil-bas<br/>seuil-milieu<br/>seuil-haut"]
    RESUME["<b>Résumé</b><br/>◆ type-résumé"]
    JOURNEE["<b>Journée</b><br/>◆ date-journée"]
    COMMENTAIRE["<b>Commentaire</b><br/>◆ texte-commentaire"]
    CATEGORIE["<b>Catégorie</b><br/>◆ catégorie-commentaire"]
    COLONNE["<b>Colonne météo</b><br/>◆ colonne-météo"]
    reunir(["<b>Réunir</b>"])
    resumer(["<b>Résumer</b>"])
    ponderer(["<b>Pondérer</b>"])
    relever(["<b>Relever</b><br/>valeur-nombre<br/>valeur-texte"])
    noter(["<b>Noter</b><br/>ordre-commentaire"])
    recevoir(["<b>Recevoir</b>"])
    GROUPE ---|"0,n"| reunir
    reunir ---|"1,1"| MESURE
    MESURE ---|"0,1 est pondérée"| ponderer
    MESURE ---|"0,n sert de poids"| ponderer
    MESURE ---|"0,n"| resumer
    resumer ---|"0,n"| RESUME
    MESURE ---|"0,n"| relever
    relever ---|"0,n"| JOURNEE
    JOURNEE ---|"0,n"| noter
    noter ---|"1,n"| COMMENTAIRE
    noter ---|"0,n"| CATEGORIE
    MESURE ---|"0,1"| recevoir
    recevoir ---|"0,1"| COLONNE
```

## Entités

| Entité | Identifiant | Propriétés |
|---|---|---|
| Groupe | id-groupe | nom-groupe, ordre-groupe |
| Mesure | id-mesure | nom-mesure, ordre-mesure, mesure-suivie, type-mesure, unité-mesure, nombre-décimales, couleur-basse, couleur-milieu, couleur-haute, seuil-bas, seuil-milieu, seuil-haut |
| Résumé | type-résumé | - |
| Journée | date-journée | - |
| Commentaire | texte-commentaire | - |
| Catégorie | catégorie-commentaire | - |
| Colonne météo | colonne-météo | - |

## Associations

| Association | Entités et cardinalités | Propriétés | Règle de gestion |
|---|---|---|---|
| Réunir | Groupe (0,n), Mesure (1,1) | - | Une mesure appartient à un seul groupe. Un groupe peut être vide. |
| Résumer | Mesure (0,n), Résumé (0,n) | - | Une mesure a autant de résumés que le gérant en choisit, ou aucun. |
| Pondérer | Mesure pondérée (0,1), Mesure servant de poids (0,n) | - | Une mesure a au plus un poids. Une même mesure peut servir de poids à plusieurs autres. |
| Relever | Mesure (0,n), Journée (0,n) | valeur-nombre, valeur-texte | Une mesure a au plus une valeur par journée. Une journée peut n'avoir que des commentaires. |
| Noter | Journée (0,n), Commentaire (1,n), Catégorie (0,n) | ordre-commentaire | Une journée a zéro, un ou plusieurs commentaires dans chaque catégorie. Un même texte peut être noté plusieurs jours, et dans les deux catégories le même jour, mais une seule fois par jour et par catégorie. |
| Recevoir | Mesure (0,1), Colonne météo (0,1) | - | Une mesure reçoit au plus une colonne des relevés météo. Une colonne va à une mesure au plus, ou à aucune : elle n'est alors pas reprise. |

Noter relie trois entités : c'est l'ensemble de la journée, de la catégorie et du texte qui désigne un commentaire noté. L'ordre dépend des trois.

Recevoir dit où iront les valeurs des prochains relevés météo. Les valeurs déjà reprises relèvent de Relever, comme celles qui sont saisies : rien ne les en distingue, et changer la destination d'une colonne ne les déplace pas.

Les périodes ne figurent pas dans le modèle : leur type et leur début se déduisent des dates et de l'affichage choisi, et elles n'ont plus de commentaire propre (EX-09, retirée). Les commentaires d'une période sont ceux de ses journées (EX-11).

## Règles non représentées

Valeurs :

- Une valeur relevée est soit valeur-nombre, soit valeur-texte, selon le type-mesure de la mesure. Jamais les deux, ni aucune.
- Une valeur absente se traduit par l'absence de l'association Relever, et non par zéro.
- type-mesure ne change plus dès que la mesure a une valeur.

Journées et commentaires :

- Une journée n'existe que si elle a au moins une valeur ou un commentaire.
- catégorie-commentaire vaut « positif » ou « négatif ».
- texte-commentaire tient sur une ligne et n'est jamais vide.
- Dans une même liste, c'est-à-dire pour une journée et une catégorie, deux commentaires n'ont pas le même ordre-commentaire.

Mesures :

- nom-mesure est unique dans son groupe, et nom-groupe est unique.
- unité-mesure, nombre-décimales, les couleurs, les seuils et les résumés ne concernent que les mesures de type nombre.
- Le résumé « moyenne pondérée » ne peut être choisi que si la mesure a un poids.
- Le poids est une autre mesure, de type nombre.

Couleurs :

- Chaque couleur et chaque seuil est facultatif et indépendant des autres. Une couleur absente est présentée comme « blanc ».
- Les seuils présents vont en croissant, sans égalité : seuil-bas, seuil-milieu, puis seuil-haut.
- Les couleurs et les seuils dépendent de la mesure seule, et non d'un résumé ou d'une période : un même nombre a la même couleur partout. Seule la progression a une autre échelle, qui se calcule et n'a pas de seuils.

Météo :

- colonne-météo est l'une des sept colonnes que Vidimost sait reprendre.
- Une mesure qui reçoit une colonne est de type nombre, suivie ou non.
- Une valeur n'est reprise que si la journée est terminée et si la mesure n'a pas encore de valeur ce jour-là.
- Dans un relevé météo, les valeurs sont dans le format d'Open-Meteo. Seule la valeur convertie entre dans le modèle, comme valeur-nombre.

Suppressions :

- Supprimer une mesure efface ses valeurs, ses résumés choisis et son lien avec une colonne-météo, qui n'a alors plus de destination. C'est refusé tant qu'elle sert de poids.
- Supprimer un groupe est refusé tant qu'il réunit des mesures.
