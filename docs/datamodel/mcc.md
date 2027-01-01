# Modèle conceptuel de communication

Statut : validé · Mis à jour le 2027-01-01

S'appuie sur le [dictionnaire de données](dd.md), le [PRD](../prd/produit.md) et la spec [Importer la météo depuis un fichier Open-Meteo](../specs/importer-open-meteo.md).

## Acteurs

Les acteurs sont des rôles. Les trois rôles internes sont aujourd'hui tenus par la même personne.

| Acteur | Interne / externe | Rôle |
|---|---|---|
| Gérant | interne | décide ce qui est suivi (groupes, mesures, résumés, couleurs, mesures qui reçoivent la météo), réunit l'historique et établit les bilans |
| Historien | interne | constitue l'historique (saisie, corrections, reprise du tableur et de la météo, commentaires) et le remet au gérant |
| Lecteur | interne | consulte les journées, les résumés et les évolutions |
| Open-Meteo | externe | fournit la météo quotidienne d'un lieu |

Vidimost n'est pas un acteur : c'est le système qui transporte les messages. Le tableur non plus : c'est un document dont se sert l'historien. Le fichier CSV d'Open-Meteo en est un aussi, mais l'organisme qui l'établit est un acteur. L'historien télécharge ce fichier lui-même : Vidimost n'échange rien avec Open-Meteo.

## Matrice des flux

| Émetteur ↓ / Récepteur → | Gérant | Historien | Lecteur | Open-Meteo |
|---|---|---|---|---|
| Gérant | - | définir la saisie, retirer une mesure | présenter l'historique, présenter un bilan | - |
| Historien | proposer des mesures, rendre compte de la reprise, transmettre l'historique, évaluer un retrait | - | - | - |
| Lecteur | - | - | - | - |
| Open-Meteo | - | fournir la météo | - | - |

Le gérant est l'intermédiaire entre l'historien et le lecteur, qui n'échangent rien directement.

## Messages

```mermaid
flowchart LR
    H(["Historien"])
    G(["Gérant"])
    L(["Lecteur"])
    O(["Open-Meteo"]):::externe
    H -->|"mesures du tableur"| G
    G -->|"fiche de saisie"| H
    G -->|"destination de la météo"| H
    O -->|"relevé météo"| H
    H -->|"valeurs concernées"| G
    G -->|"retrait de mesure"| H
    H -->|"compte rendu de reprise"| G
    H -->|"journée"| G
    G -->|"détail de journée"| L
    G -->|"résumé de période"| L
    G -->|"évolution de mesure"| L
    classDef externe stroke-dasharray: 5 5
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

#### destination de la météo (Gérant, Historien)

Pour chaque colonne-météo, la mesure qui la reçoit, ou aucune. Une colonne va à une mesure au plus, et une mesure reçoit une colonne au plus. La mesure existe déjà et elle est de type nombre. Ce choix vaut pour les reprises suivantes, jusqu'à ce que le gérant le change ou supprime la mesure.

- colonne-météo
- id-mesure
- nom-groupe
- nom-mesure

### fournir la météo

#### relevé météo (Open-Meteo, Historien)

Un relevé couvre plusieurs journées. Ses valeurs sont encore dans le format d'Open-Meteo : l'historien ne transmet au gérant que les valeurs converties, dans le message « journée ».

- date-journée
- colonne-météo
- valeur-nombre, avant conversion

### rendre compte de la reprise

#### compte rendu de reprise (Historien, Gérant)

Le même message sert à la reprise du tableur et à celle de la météo. Si une valeur existe déjà pour la même mesure et la même journée, elle est conservée. Celle du fichier ne figure parmi les rejets que si elle est différente. Pour les commentaires, la règle porte sur la journée entière : si elle en a déjà au moins un, aucun n'est ajouté, et seuls ceux du tableur absents de ses deux listes figurent parmi les rejets.

- rejet-import (calculée), un par valeur ou commentaire non repris ; un seul pour une journée en cours ou future d'un relevé météo
- colonne-météo, pour celles du relevé qui n'ont pas de destination, ou qui en ont une mais manquent dans le relevé

### transmettre l'historique

#### journée (Historien, Gérant)

Le même message sert à la saisie, à la correction d'une journée passée (EX-03) et à la reprise du tableur (EX-07) ou de la météo. Il peut être incomplet. Le tableur ne donne pas la catégorie d'un commentaire : à la reprise, elle est toujours « positif ».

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

La mesure et ses valeurs sont supprimées. Si elle recevait une colonne-météo, celle-ci n'a plus de destination. Refusé si elle sert de poids à une autre. Pour garder les valeurs, le gérant cesse de la suivre dans la fiche de saisie.

- id-mesure
