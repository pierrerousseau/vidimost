# Étape dd : dictionnaire de données

But : lister les données élémentaires à stocker, sans se demander encore comment elles se structurent ni qui s'en sert.

## Construction

Procéder en passes successives, une préoccupation à la fois :

1. **Collecter** : parcourir chaque document et chaque besoin (PRD, exemples, écrans, fichiers existants) et noter toutes les données, doublons compris. Chercher aussi celles qui s'échangent de façon informelle.
2. **Classifier** : élémentaire, calculée ou composée. Seules les élémentaires restent dans le dictionnaire. Les autres vont dans un tableau à part avec leur formule, car le MCC en aura besoin.
3. **Typer** : type, format, contraintes, exemple réaliste.
4. **Épurer** : fusionner les doublons (deux noms pour une même donnée) et séparer les homonymes (un même nom pour deux données).

Une valeur calculée à partir de données qui changent, mais qui doit rester figée (prix payé au moment de la vente, par exemple), est une donnée élémentaire à part entière.

## Format

Mnémonique en minuscules avec tirets, précisé par l'objet décrit : `nom-adhérent`, pas `nom`.

    ## Données élémentaires
    | Mnémonique | Description | Type | Format | Divers | Exemple |
    |---|---|---|---|---|---|
    | no-carte | numéro de carte d'un adhérent | entier | - | séquentiel, unique | 1337 |
    | nom-adhérent | nom d'un adhérent | texte | 50 car. max | donnée personnelle | Robert Du |
    | date-inscription | date d'inscription à une activité | date | AAAA-MM-JJ | - | 2026-10-06 |

    ## Données calculées ou composées (non stockées)
    | Mnémonique | Description | Formule ou composition |
    |---|---|---|
    | nombre-inscrits | nombre d'inscrits à une activité | nombre d'inscriptions de l'activité |

Types : entier, décimal, texte, booléen, date, date-heure. Garder ces termes et non ceux d'un SGBD, qui relèvent du MPD. Préciser dans « Divers » l'unité, l'unicité, le caractère facultatif, les valeurs permises et les données personnelles.

Un dictionnaire se consulte à plat : un seul tableau par catégorie, trié par ordre alphabétique des mnémoniques. La seule séparation est celle entre données élémentaires et données calculées ou composées. Regrouper par thème ou par objet anticiperait les entités du MCD.

## Contrôles

- Chaque besoin du PRD trouve ses données dans le dictionnaire.
- Aucun mnémonique n'apparaît deux fois, aucune donnée du premier tableau ne se déduit d'une autre.
- Chaque ligne a un type et un exemple.
