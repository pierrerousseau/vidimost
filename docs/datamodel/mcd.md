# Modèle conceptuel de données

Statut : validé · Mis à jour le 2026-12-28

S'appuie sur le [MCC](mcc.md) et le [dictionnaire de données](dd.md).

## Diagramme

L'identifiant de chaque entité est précédé de ◆. Les cardinalités se lisent du côté de l'entité : une mesure appartient à un groupe et un seul (1,1), un groupe réunit zéro, une ou plusieurs mesures (0,n).

```mermaid
flowchart LR
    GROUPE["<b>Groupe</b><br/>◆ id-groupe<br/>nom-groupe<br/>ordre-groupe"]
    MESURE["<b>Mesure</b><br/>◆ id-mesure<br/>nom-mesure<br/>ordre-mesure<br/>mesure-suivie<br/>type-mesure<br/>unité-mesure<br/>nombre-décimales<br/>couleur-basse<br/>couleur-milieu<br/>couleur-haute<br/>seuil-bas<br/>seuil-milieu<br/>seuil-haut"]
    RESUME["<b>Résumé</b><br/>◆ type-résumé"]
    JOURNEE["<b>Journée</b><br/>◆ date-journée<br/>commentaire-journée"]
    PERIODE["<b>Période</b><br/>◆ type-période<br/>◆ début-période<br/>commentaire-période"]
    reunir(["<b>Réunir</b>"])
    resumer(["<b>Résumer</b>"])
    ponderer(["<b>Pondérer</b>"])
    relever(["<b>Relever</b><br/>valeur-nombre<br/>valeur-texte"])
    couvrir(["<b>Couvrir</b>"])
    GROUPE ---|"0,n"| reunir
    reunir ---|"1,1"| MESURE
    MESURE ---|"0,1 est pondérée"| ponderer
    MESURE ---|"0,n sert de poids"| ponderer
    MESURE ---|"0,n"| resumer
    resumer ---|"0,n"| RESUME
    MESURE ---|"0,n"| relever
    relever ---|"0,n"| JOURNEE
    JOURNEE ---|"1,n"| couvrir
    couvrir ---|"1,n"| PERIODE
```

## Entités

| Entité | Identifiant | Propriétés |
|---|---|---|
| Groupe | id-groupe | nom-groupe, ordre-groupe |
| Mesure | id-mesure | nom-mesure, ordre-mesure, mesure-suivie, type-mesure, unité-mesure, nombre-décimales, couleur-basse, couleur-milieu, couleur-haute, seuil-bas, seuil-milieu, seuil-haut |
| Résumé | type-résumé | - |
| Journée | date-journée | commentaire-journée |
| Période | type-période et début-période | commentaire-période |

## Associations

| Association | Entités et cardinalités | Propriétés | Règle de gestion |
|---|---|---|---|
| Réunir | Groupe (0,n), Mesure (1,1) | - | Une mesure appartient à un seul groupe. Un groupe peut être vide. |
| Résumer | Mesure (0,n), Résumé (0,n) | - | Une mesure a autant de résumés que le gérant en choisit, ou aucun. |
| Pondérer | Mesure pondérée (0,1), Mesure servant de poids (0,n) | - | Une mesure a au plus un poids. Une même mesure peut servir de poids à plusieurs autres. |
| Relever | Mesure (0,n), Journée (0,n) | valeur-nombre, valeur-texte | Une mesure a au plus une valeur par journée. Une journée peut n'avoir qu'un commentaire. |
| Couvrir | Période (1,n), Journée (1,n) | - | Une journée appartient à une semaine, un mois et une année. Une période n'existe que si elle couvre au moins une journée. |

Couvrir se déduit entièrement des dates. Elle figure ici pour montrer le lien, mais n'aura pas à être stockée.

## Règles non représentées

Valeurs :

- Une valeur relevée est soit valeur-nombre, soit valeur-texte, selon le type-mesure de la mesure. Jamais les deux, ni aucune.
- Une valeur absente se traduit par l'absence de l'association Relever, et non par zéro.
- type-mesure ne change plus dès que la mesure a une valeur.

Mesures :

- nom-mesure est unique dans son groupe, et nom-groupe est unique.
- unité-mesure, nombre-décimales, les couleurs, les seuils et les résumés ne concernent que les mesures de type nombre.
- Le résumé « moyenne pondérée » ne peut être choisi que si la mesure a un poids.
- Le poids est une autre mesure, de type nombre.

Couleurs :

- Chaque couleur et chaque seuil est facultatif et indépendant des autres. Une couleur absente est présentée comme « blanc ».
- Les seuils présents vont en croissant, sans égalité : seuil-bas, seuil-milieu, puis seuil-haut.
- Les couleurs et les seuils dépendent de la mesure seule, et non d'un résumé ou d'une période : un même nombre a la même couleur partout. Seule la progression a une autre échelle, qui se calcule et n'a pas de seuils.

Suppressions :

- Supprimer une mesure efface ses valeurs et ses résumés choisis. C'est refusé tant qu'elle sert de poids.
- Supprimer un groupe est refusé tant qu'il réunit des mesures.

Périodes :

- début-période est un lundi pour une semaine, le 1er pour un mois, le 1er janvier pour une année.
- Seule une période qui couvre au moins une journée peut recevoir un commentaire.
