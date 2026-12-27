# Étape mcd : modèle conceptuel de données

But : regrouper les données en entités et les relier par des associations, sans choix technique. Ni clé étrangère, ni table, ni type SQL à ce stade.

## Vocabulaire

- **Propriété** : donnée élémentaire du DD, présente à un seul endroit du modèle.
- **Entité** : élément qui a une existence propre. Elle porte un nom, un identifiant unique, et participe à au moins une association.
- **Association** : lien sans existence propre, nommé par un verbe. Elle relie une entité à elle-même (réflexive), ou deux entités ou plus. Elle peut porter des propriétés. Son identifiant est formé de ceux des entités liées.
- **Cardinalités** : `min,max`, notées du côté de l'entité, avec min valant 0 ou 1 et max valant 1 ou n. Elles disent combien de fois une occurrence de **cette** entité participe à l'association. C'est l'inverse de la lecture UML.

## Construction

1. Partir d'un modèle vide et prendre les messages du MCC détaillé un par un.
2. Placer chaque donnée non calculée dans une entité existante, ou en créer une si aucune ne convient. Une donnée qui dépend de plusieurs entités à la fois va dans l'association qui les relie.
3. Deux données d'un même message sont souvent liées : elles vont dans la même entité, ou dans deux entités associées.
4. Ajouter les associations sans propriété, puis les cardinalités.
5. Valider par les contrôles ci-dessous.

Écrire chaque association en phrases pour faire confirmer ses cardinalités : « un adhérent participe à zéro, une ou plusieurs activités ; une activité peut n'avoir aucun participant ».

Comme une association est identifiée par les entités qu'elle relie, un même couple n'y figure qu'une fois. Si le lien peut se répéter (réinscription, nouvel emprunt), en faire une entité, ou ajouter une entité qui distingue les occurrences.

## Format

Diagramme en Mermaid : entités en rectangles, identifiant précédé de ◆, associations en formes arrondies.

```mermaid
flowchart LR
    ADHERENT["<b>Adhérent</b><br/>◆ no-carte<br/>nom-adhérent"]
    ACTIVITE["<b>Activité</b><br/>◆ id-activité<br/>nom-activité"]
    ANIMATEUR["<b>Animateur</b><br/>◆ id-animateur<br/>nom-animateur"]
    participer(["<b>Participer</b><br/>date-inscription"])
    animer(["<b>Animer</b>"])
    ADHERENT ---|"0,n"| participer
    participer ---|"0,n"| ACTIVITE
    ANIMATEUR ---|"0,n"| animer
    animer ---|"1,1"| ACTIVITE
```

Sous le diagramme :

    ## Entités
    | Entité | Identifiant | Propriétés |
    |---|---|---|

    ## Associations
    | Association | Entités et cardinalités | Propriétés | Règle de gestion |
    |---|---|---|---|
    | Animer | Animateur (0,n), Activité (1,1) | - | Une activité est animée par un seul animateur. |

    ## Règles non représentées
    <contraintes que le modèle n'exprime pas, par exemple « la date de fin suit la date de début »>

## Contrôles

- **Unicité** : chaque propriété apparaît une seule fois dans le modèle.
- **1re forme normale** : aucune propriété n'est décomposable ou multiple. « Auteurs » dans Livre devient une entité.
- **2e forme normale** : toute propriété dépend de l'identifiant entier. Vérifier surtout les associations porteuses : `nom-activité` n'a rien à faire dans Participer.
- **3e forme normale** : toute propriété dépend directement de l'identifiant. Si `ville` se déduit de `code-postal`, il y a transitivité. En tirer une entité, ou noter pourquoi on s'en écarte.
- **Exhaustivité** : chaque donnée non calculée du MCC détaillé, et chaque donnée élémentaire du DD, se retrouve dans le modèle, et inversement.
- **Rejeu** : reprendre chaque message du MCC et vérifier que le modèle permet de le reconstituer.
