# Étape mpd : modèle physique de données

But : traduire le MCD en base réelle, avec un script SQL exécutable. Le cours s'arrête avant cette étape ; les règles ci-dessous sont celles du passage classique de Merise au relationnel. Le modèle logique (MLD) est ici une étape intermédiaire, écrite dans `mpd.md`.

## Choisir le SGBD

Reprendre celui du projet (configuration, dépendances, contraintes du PRD). S'il n'y en a pas, poser la question en recommandant PostgreSQL, sauf raison contraire.

## 1. Passer du MCD au modèle logique

| Dans le MCD | Devient |
|---|---|
| Entité | Une table, dont l'identifiant est la clé primaire |
| Association binaire, max 1 d'un seul côté | Une clé étrangère dans la table du côté `x,1`, avec les propriétés de l'association. `1,1` : `NOT NULL`. `0,1` : facultative |
| Association binaire, max 1 des deux côtés | Une clé étrangère `UNIQUE`, placée du côté `1,1` s'il existe |
| Association binaire, max n des deux côtés | Une table, dont la clé primaire réunit les deux clés étrangères |
| Association entre trois entités ou plus | Une table avec toutes les clés étrangères. La clé primaire les réunit toutes, sauf si une branche est en `x,1` : l'identifiant de cette entité suffit alors |
| Association réflexive | Mêmes règles, avec un nom de colonne par rôle (`responsable_id`) |

Écrire le résultat sous forme compacte, clé primaire en gras et clé étrangère préfixée par # :

    activite (**id**, nom, #animateur_id)
    participation (**#adherent_no_carte, #activite_id**, date_inscription)

Un minimum à 1 du côté `1,n` (« une commande a au moins une ligne ») ne s'exprime pas par une simple clé étrangère. Le noter dans les règles à la charge de l'application.

## 2. Adapter au SGBD

- **Noms** : `snake_case`, sans accent ni mot réservé, tables au singulier, sauf convention déjà en place dans le projet.
- **Types** : `numeric` pour l'argent et jamais de flottant, date-heure avec fuseau. En PostgreSQL, préférer `text` et un `CHECK` pour limiter une longueur.
- **Contraintes** : reprendre celles du DD et du MCD (`NOT NULL`, `UNIQUE`, `CHECK`). Une règle tenue par la base l'est pour tous les programmes qui y écrivent.
- **Suppressions** : choisir `ON DELETE` pour chaque clé étrangère selon la règle métier. Dans le doute, laisser le blocage par défaut : `CASCADE` efface sans prévenir.
- **Index** : PostgreSQL n'indexe pas les clés étrangères. Ajouter un index sur celles qui ne commencent pas déjà une clé. Pour les autres index, attendre un besoin réel.
- **Données calculées** : ne pas les stocker. Proposer une vue si elles servent souvent.

## 3. Écrire les fichiers

`schema.sql` crée les tables dans l'ordre des dépendances, sans `DROP` : ce script pourrait être lancé sur une base remplie.

```sql
CREATE TABLE animateur (
    id   integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nom  text NOT NULL CHECK (char_length(nom) <= 50)
);

CREATE TABLE adherent (
    no_carte  integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nom       text NOT NULL CHECK (char_length(nom) <= 50)
);

CREATE TABLE activite (
    id            integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nom           text NOT NULL,
    animateur_id  integer NOT NULL REFERENCES animateur (id)
);
CREATE INDEX activite_animateur_id_idx ON activite (animateur_id);

CREATE TABLE participation (
    adherent_no_carte  integer NOT NULL REFERENCES adherent (no_carte),
    activite_id        integer NOT NULL REFERENCES activite (id),
    date_inscription   date NOT NULL,
    PRIMARY KEY (adherent_no_carte, activite_id)
);
CREATE INDEX participation_activite_id_idx ON participation (activite_id);
```

Si le projet a déjà un outil de migration ou un ORM, ne pas créer une seconde source de vérité : demander si le schéma doit passer par lui.

`mpd.md` contient le SGBD et sa version, le modèle logique, un diagramme, la correspondance entre mnémoniques du DD et colonnes, les choix qui s'écartent du MCD avec leur raison, et les règles à la charge de l'application.

```mermaid
erDiagram
    animateur ||--o{ activite : anime
    adherent ||--o{ participation : "s'inscrit"
    activite ||--o{ participation : accueille
    activite {
        integer id PK
        text nom
        integer animateur_id FK
    }
    participation {
        integer adherent_no_carte PK, FK
        integer activite_id PK, FK
        date date_inscription
    }
```

## Contrôles

- Chaque entité et chaque association du MCD a sa traduction, et chaque propriété sa colonne.
- Chaque cardinalité est tenue par une contrainte, ou listée dans les règles à la charge de l'application.
- Exécuter `schema.sql` sur une base vide et jetable, jamais sur une base existante. Y insérer un petit jeu de données, puis un cas interdit que la base doit refuser. Si aucun SGBD n'est disponible, dire clairement que le script n'a pas été testé.
