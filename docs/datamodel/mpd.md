# Modèle physique de données

Statut : validé · Mis à jour le 2026-12-27

S'appuie sur le [MCD](mcd.md) et le [dictionnaire de données](dd.md). Le script est dans [schema.sql](schema.sql).

SGBD : SQLite 3.37 ou plus ([ADR-0004](../adr/0004-stocker-les-donnees-dans-sqlite.md)), en SQL direct ([ADR-0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md)).

## Modèle logique

Clé primaire en gras, clé étrangère précédée de #.

- groupe (**id**, nom, ordre)
- mesure (**id**, #groupe_id, nom, ordre, suivie, type, unite, decimales, #poids_id)
- resume_choisi (**#mesure_id, type_resume**, type_mesure)
- journee (**jour**, commentaire)
- valeur (**#mesure_id, #jour**, type_mesure, nombre, texte)
- commentaire_periode (**type_periode, debut**, commentaire)

## Diagramme

```mermaid
erDiagram
    groupe ||--o{ mesure : "réunit"
    mesure |o--o{ mesure : "sert de poids à"
    mesure ||--o{ resume_choisi : "est résumée par"
    mesure ||--o{ valeur : "est relevée"
    journee ||--o{ valeur : "contient"
    groupe {
        INTEGER id PK
        TEXT nom UK
        INTEGER ordre
    }
    mesure {
        INTEGER id PK
        INTEGER groupe_id FK
        TEXT nom
        INTEGER ordre
        INTEGER suivie
        TEXT type
        TEXT unite
        INTEGER decimales
        INTEGER poids_id FK
    }
    resume_choisi {
        INTEGER mesure_id PK, FK
        TEXT type_resume PK
        TEXT type_mesure FK
    }
    journee {
        TEXT jour PK
        TEXT commentaire
    }
    valeur {
        INTEGER mesure_id PK, FK
        TEXT jour PK, FK
        TEXT type_mesure FK
        REAL nombre
        TEXT texte
    }
    commentaire_periode {
        TEXT type_periode PK
        TEXT debut PK
        TEXT commentaire
    }
```

## Correspondance

| Mnémonique | Colonne |
|---|---|
| commentaire-journée | journee.commentaire |
| commentaire-période | commentaire_periode.commentaire |
| date-journée | journee.jour, valeur.jour |
| début-période | commentaire_periode.debut |
| id-groupe | groupe.id, mesure.groupe_id |
| id-mesure | mesure.id, mesure.poids_id, resume_choisi.mesure_id, valeur.mesure_id |
| mesure-suivie | mesure.suivie (0 ou 1) |
| nom-groupe | groupe.nom |
| nom-mesure | mesure.nom |
| nombre-décimales | mesure.decimales |
| ordre-groupe | groupe.ordre |
| ordre-mesure | mesure.ordre |
| type-mesure | mesure.type, resume_choisi.type_mesure, valeur.type_mesure |
| type-période | commentaire_periode.type_periode |
| type-résumé | resume_choisi.type_resume |
| unité-mesure | mesure.unite |
| valeur-nombre | valeur.nombre |
| valeur-texte | valeur.texte |

## Écarts avec le MCD

- **Résumé n'a pas de table.** L'entité ne contient que son identifiant, pris dans une liste fixe de cinq valeurs. Un contrôle sur `type_resume` suffit.
- **Période ne garde que ses commentaires.** Une période se déduit des dates : seule celle qui a un commentaire est enregistrée, d'où le nom `commentaire_periode`.
- **Couvrir n'est pas stockée**, comme prévu dans le MCD.
- **Le type de la mesure est répété** dans `valeur` et `resume_choisi`. Cette redondance est contrôlée par une clé étrangère sur (id, type). Elle permet à la base d'exiger une valeur du bon type, de réserver les résumés aux nombres et de figer le type dès qu'une valeur existe.

## Règles à la charge du programme

- Activer les clés étrangères à chaque connexion : `PRAGMA foreign_keys = ON`.
- Ne proposer la moyenne pondérée que si la mesure a un poids.
- N'accepter un commentaire que sur une période qui couvre au moins une journée.
- Annoncer le nombre de valeurs effacées avant de supprimer une mesure. La base efface ensuite les valeurs et les résumés choisis.
- Enregistrer l'absence d'un commentaire comme `NULL`, car un texte vide est refusé.
- Afficher les groupes et les mesures par `ordre`. Deux ordres égaux sont acceptés, pour pouvoir les échanger.
- Calculer le numéro ISO d'une semaine en Python : SQLite ne le fournit qu'à partir de la version 3.46. Le lundi d'une semaine s'obtient en SQL avec `date(jour, 'weekday 0', '-6 days')`.

## Vérifications

Faites le 2026-12-27 avec SQLite 3.45.1, sur des bases en mémoire :

- Le script s'exécute, et l'exemple de EX-05 donne bien 17,5.
- Les 24 cas interdits essayés sont refusés, dont `12;5` comme nombre, un 30 février, une semaine qui commence un mardi et la suppression d'une mesure qui sert de poids.
- L'historique réel du tableur a été chargé : 1 105 journées et 49 795 valeurs. Seules 3 valeurs sont refusées, toutes mal tapées.
- Sur 8 899 résumés comparés au tableur, 8 869 sont identiques. Les 30 écarts viennent du tableur : formules erronées, ou zéro affiché pour une période sans donnée.
- Tous les résumés hebdomadaires de l'historique se calculent en moins de 0,1 seconde : les recalculer à la demande ne pose pas de problème de vitesse.
