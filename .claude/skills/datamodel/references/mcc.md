# Étape mcc : modèle conceptuel de communication

But : décrire qui transmet quoi à qui. C'est de ces messages que sortiront les entités et les associations du MCD.

## Construction

1. **Acteurs** : lister les émetteurs et récepteurs d'information, internes ou externes au système. Un acteur est un rôle, pas une personne : si une seule personne utilise le système, distinguer les rôles qu'elle tient (régler, alimenter, consulter…). Le système modélisé n'est pas un acteur, car c'est lui qui transporte les messages. Un fichier ou un outil non plus : retenir le rôle qui s'en sert. Un organisme tiers qui envoie ou reçoit de l'information est un acteur externe.
2. **Flux** : partir du système vu comme une boîte noire et de ses échanges avec l'extérieur, puis le découper par domaine d'activité jusqu'à n'avoir plus que des acteurs. Nommer chaque flux par un verbe et vérifier l'ensemble avec la matrice des flux.
3. **Messages** : prendre les flux dans l'ordre chronologique, ce qui évite les oublis, et décomposer chacun en messages. Un message transmet une information complète, d'un émetteur à un récepteur.
4. **MCC détaillé** : pour chaque message, lister les données transportées avec les mnémoniques du DD. Les données calculées sont admises ici, suivies de `(calculée)`.

Ces quatre temps se suivent. Écrire directement le MCC détaillé fait sauter des messages.

## Format

    ## Acteurs
    | Acteur | Interne / externe | Rôle |
    |---|---|---|

    ## Matrice des flux
    | Émetteur ↓ / Récepteur → | Adhérent | Secrétariat |
    |---|---|---|
    | Adhérent | - | s'inscrire |
    | Secrétariat | informer | - |

    ## Messages
    <un diagramme par flux, ou un seul si l'ensemble reste lisible>

    ## MCC détaillé
    ### s'inscrire
    #### bulletin d'inscription (Adhérent, Secrétariat)
    - no-carte
    - nom-adhérent
    - nom-activité
    - date-inscription

L'ordre entre parenthèses est toujours (émetteur, récepteur).

Diagramme en Mermaid, acteurs externes en pointillés :

```mermaid
flowchart LR
    adherent(["Adhérent"]):::externe
    secretariat(["Secrétariat"])
    adherent -->|"bulletin d'inscription"| secretariat
    secretariat -->|"programme des activités"| adherent
    classDef externe stroke-dasharray: 5 5
```

## Contrôles

- Chaque flux de la matrice est décomposé en au moins un message, et chaque message appartient à un flux.
- Les acteurs portent le même nom partout.
- Chaque donnée d'un message existe dans le DD, ou parmi ses données calculées.
- Chaque donnée du DD circule dans au moins un message. Sinon, soit un message manque, soit la donnée est inutile : poser la question. Les identifiants techniques font exception.
