# Modèle conceptuel de communication

Statut : validé · Mis à jour le 2026-12-31

S'appuie sur le [dictionnaire de données](dd.md) et le [PRD](../prd/produit.md).

## Acteurs

Les acteurs sont des rôles. Ils sont aujourd'hui tenus par la même personne.

| Acteur | Interne / externe | Rôle |
|---|---|---|
| Gérant | interne | décide ce qui est suivi (groupes, mesures, résumés, couleurs), réunit l'historique et établit les bilans |
| Historien | interne | constitue l'historique (saisie, corrections, reprise du tableur, commentaires) et le remet au gérant |
| Lecteur | interne | consulte les journées, les résumés et les évolutions |

Vidimost n'est pas un acteur : c'est le système qui transporte les messages. Le tableur non plus : c'est un document dont se sert l'historien. Aucun acteur externe n'intervient.

## Matrice des flux

| Émetteur ↓ / Récepteur → | Gérant | Historien | Lecteur |
|---|---|---|---|
| Gérant | - | définir la saisie, retirer une mesure | présenter l'historique, présenter un bilan |
| Historien | proposer des mesures, rendre compte de la reprise, transmettre l'historique, évaluer un retrait | - | - |
| Lecteur | - | - | - |

Le gérant est l'intermédiaire entre l'historien et le lecteur, qui n'échangent rien directement.

## Messages

```mermaid
flowchart LR
    H(["Historien"])
    G(["Gérant"])
    L(["Lecteur"])
    H -->|"mesures du tableur"| G
    G -->|"fiche de saisie"| H
    H -->|"valeurs concernées"| G
    G -->|"retrait de mesure"| H
    H -->|"compte rendu de reprise"| G
    H -->|"journée"| G
    G -->|"détail de journée"| L
    G -->|"résumé de période"| L
    G -->|"évolution de mesure"| L
```

## MCC détaillé

Les flux suivent l'ordre chronologique, de la mise en place à la consultation.

### proposer des mesures

#### mesures du tableur (Historien, Gérant)

Les colonnes du tableur deviennent des groupes et des mesures, dans le même ordre. Le gérant complète ensuite les autres réglages, couleurs comprises : les règles de couleur du tableur ne sont pas reprises (EX-10).

- nom-groupe
- ordre-groupe
- nom-mesure
- ordre-mesure

### définir la saisie

#### fiche de saisie (Gérant, Historien)

Ce que l'historien doit renseigner chaque jour, et dans quel ordre.

- id-groupe
- nom-groupe
- ordre-groupe
- id-mesure
- nom-mesure
- ordre-mesure
- mesure-suivie
- type-mesure
- unité-mesure

### rendre compte de la reprise

#### compte rendu de reprise (Historien, Gérant)

Si une valeur existe déjà pour la même mesure et la même journée, elle est conservée. Celle du tableur ne figure parmi les rejets que si elle est différente. Pour les commentaires, la règle porte sur la journée entière : si elle en a déjà au moins un, aucun n'est ajouté, et seuls ceux du tableur absents de ses deux listes figurent parmi les rejets.

- rejet-import (calculée), un par valeur ou commentaire du tableur non repris

### transmettre l'historique

#### journée (Historien, Gérant)

Le même message sert à la saisie, à la correction d'une journée passée (EX-03) et à la reprise du tableur (EX-07). Il peut être incomplet. Le tableur ne donne pas la catégorie d'un commentaire : à la reprise, elle est toujours « positif ».

- date-journée
- id-mesure
- valeur-nombre
- valeur-texte
- texte-commentaire, aucun, un ou plusieurs par catégorie-commentaire
- catégorie-commentaire
- ordre-commentaire

### présenter l'historique

#### détail de journée (Gérant, Lecteur)

- date-journée
- nom-groupe, selon ordre-groupe
- nom-mesure, selon ordre-mesure
- unité-mesure
- valeur-nombre
- valeur-texte
- nuance-case (calculée), une par valeur-nombre, d'après les couleurs de la mesure et son échelle-mesure (calculée)
- texte-commentaire, par catégorie-commentaire et selon ordre-commentaire

### présenter un bilan

#### résumé de période (Gérant, Lecteur)

Le gérant choisit les résumés de chaque mesure, et leur présentation, couleurs comprises (EX-10).

- type-période (calculée)
- début-période (calculée)
- fin-période (calculée)
- libellé-période (calculée), formé pour une semaine de année-semaine (calculée) et numéro-semaine (calculée)
- période-incomplète (calculée)
- nom-groupe
- nom-mesure
- unité-mesure
- type-résumé, un ou plusieurs par mesure
- nombre-décimales
- moyenne-période (calculée)
- minimum-période (calculée)
- maximum-période (calculée)
- moyenne-pondérée-période (calculée), avec l'id-mesure de la mesure qui sert de poids
- progression-période (calculée)
- couleur-basse, couleur-milieu et couleur-haute
- seuil-bas, seuil-milieu et seuil-haut, dont se déduit l'échelle-mesure (calculée)
- échelle-progression (calculée), pour la seule progression
- nuance-case (calculée), une par résultat
- commentaires-période (calculée), chacun avec sa date-journée et sa catégorie-commentaire

#### évolution de mesure (Gérant, Lecteur)

- nom-mesure
- unité-mesure
- nombre-décimales
- par jour : date-journée et valeur-nombre
- par semaine, mois ou année : libellé-période (calculée) et le résultat d'un type-résumé, même s'il n'est pas choisi pour la mesure

### évaluer un retrait

#### valeurs concernées (Historien, Gérant)

Ce que perdrait l'historique si la mesure était supprimée (EX-01).

- id-mesure
- nom-mesure
- nombre-valeurs (calculée)

### retirer une mesure

#### retrait de mesure (Gérant, Historien)

La mesure et ses valeurs sont supprimées. Refusé si elle sert de poids à une autre. Pour garder les valeurs, le gérant cesse de la suivre dans la fiche de saisie.

- id-mesure
