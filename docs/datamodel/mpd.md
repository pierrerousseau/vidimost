# Modèle physique de données

Statut : validé · Mis à jour le 2026-12-31

S'appuie sur le [MCD](mcd.md) et le [dictionnaire de données](dd.md). Le script est dans [schema.sql](schema.sql), qui ne contient pas encore l'[évolution à appliquer](#évolution-à-appliquer) pour les commentaires.

SGBD : SQLite 3.37 ou plus ([ADR-0004](../adr/0004-stocker-les-donnees-dans-sqlite.md)), en SQL direct ([ADR-0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md)).

Les noms et les valeurs codées sont en anglais, comme tout le code. L'interface les affiche en français.

## Modèle logique

Clé primaire en gras, clé étrangère précédée de #.

- measure_group (**id**, name, position)
- measure (**id**, #group_id, name, position, is_tracked, value_type, unit, decimals, #weight_id, low_color, middle_color, high_color, low_threshold, middle_threshold, high_threshold)
- measure_summary (**#measure_id, summary_type**, value_type)
- daily_entry (**day**)
- daily_comment (**#day, category, comment**, position)
- daily_value (**#measure_id, #day**, value_type, number_value, text_value)

## Diagramme

```mermaid
erDiagram
    measure_group ||--o{ measure : "réunit"
    measure |o--o{ measure : "sert de poids à"
    measure ||--o{ measure_summary : "est résumée par"
    measure ||--o{ daily_value : "est relevée"
    daily_entry ||--o{ daily_value : "contient"
    daily_entry ||--o{ daily_comment : "est commentée par"
    measure_group {
        INTEGER id PK
        TEXT name UK
        INTEGER position
    }
    measure {
        INTEGER id PK
        INTEGER group_id FK
        TEXT name
        INTEGER position
        INTEGER is_tracked
        TEXT value_type
        TEXT unit
        INTEGER decimals
        INTEGER weight_id FK
        TEXT low_color
        TEXT middle_color
        TEXT high_color
        REAL low_threshold
        REAL middle_threshold
        REAL high_threshold
    }
    measure_summary {
        INTEGER measure_id PK, FK
        TEXT summary_type PK
        TEXT value_type FK
    }
    daily_entry {
        TEXT day PK
    }
    daily_comment {
        TEXT day PK, FK
        TEXT category PK
        TEXT comment PK
        INTEGER position
    }
    daily_value {
        INTEGER measure_id PK, FK
        TEXT day PK, FK
        TEXT value_type FK
        REAL number_value
        TEXT text_value
    }
```

## Correspondance

| Mnémonique | Colonne |
|---|---|
| catégorie-commentaire | daily_comment.category |
| couleur-basse | measure.low_color |
| couleur-haute | measure.high_color |
| couleur-milieu | measure.middle_color |
| date-journée | daily_entry.day, daily_value.day, daily_comment.day |
| id-groupe | measure_group.id, measure.group_id |
| id-mesure | measure.id, measure.weight_id, measure_summary.measure_id, daily_value.measure_id |
| mesure-suivie | measure.is_tracked (0 ou 1) |
| nom-groupe | measure_group.name |
| nom-mesure | measure.name |
| nombre-décimales | measure.decimals |
| ordre-commentaire | daily_comment.position |
| ordre-groupe | measure_group.position |
| ordre-mesure | measure.position |
| seuil-bas | measure.low_threshold |
| seuil-haut | measure.high_threshold |
| seuil-milieu | measure.middle_threshold |
| texte-commentaire | daily_comment.comment |
| type-mesure | measure.value_type, measure_summary.value_type, daily_value.value_type |
| type-résumé | measure_summary.summary_type |
| unité-mesure | measure.unit |
| valeur-nombre | daily_value.number_value |
| valeur-texte | daily_value.text_value |

Valeurs codées :

| Donnée | Dans le dictionnaire | En base |
|---|---|---|
| catégorie-commentaire | positif, négatif | `positive`, `negative` |
| couleur-basse, couleur-milieu, couleur-haute | rouge, orange, jaune, vert, bleu, gris | `red`, `orange`, `yellow`, `green`, `blue`, `gray` |
| type-mesure | nombre, texte | `number`, `text` |
| type-résumé | moyenne, minimum, maximum, moyenne pondérée, progression | `mean`, `min`, `max`, `weighted_mean`, `change` |

## Écarts avec le MCD

- **Résumé n'a pas de table.** L'entité ne contient que son identifiant, pris dans une liste fixe de cinq valeurs. Un contrôle sur `summary_type` suffit.
- **Commentaire et Catégorie n'ont pas de table.** Ces deux entités ne contiennent que leur identifiant : le texte et la catégorie sont écrits directement dans `daily_comment`, qui traduit Noter. Un contrôle limite `category` à ses deux valeurs.
- **Le type de la mesure est répété** dans `daily_value` et `measure_summary`. Cette redondance est contrôlée par une clé étrangère sur (id, value_type). Elle permet à la base d'exiger une valeur du bon type, de réserver les résumés aux nombres et de figer le type dès qu'une valeur existe.

## Règles à la charge du programme

- Activer les clés étrangères à chaque connexion : `PRAGMA foreign_keys = ON`.
- Ne proposer la moyenne pondérée que si la mesure a un poids.
- Annoncer le nombre de valeurs effacées avant de supprimer une mesure. La base efface ensuite les valeurs et les résumés choisis.
- Retirer les espaces au début et à la fin d'un commentaire, puis ignorer les textes vides et les doublons d'une même liste : la base refuse un texte vide, un retour à la ligne ou un doublon exact.
- Numéroter les commentaires d'une liste à partir de 1, dans l'ordre de saisie. Contrairement aux groupes et aux mesures, deux commentaires d'une même liste ne peuvent pas avoir la même position.
- Supprimer une journée qui n'a plus ni valeur ni commentaire.
- Afficher les groupes et les mesures par `position`. Deux positions égales sont acceptées, pour pouvoir les échanger.
- Enregistrer « blanc » comme `NULL` : c'est l'absence de couleur.
- Calculer les échelles et les nuances à l'affichage, à partir des couleurs, des seuils et des valeurs.
- Calculer le numéro ISO d'une semaine en Python : SQLite ne le fournit qu'à partir de la version 3.46. Le lundi d'une semaine s'obtient en SQL avec `date(day, 'weekday 0', '-6 days')`.

## Évolution à appliquer

`schema.sql` et les migrations changeront ensemble, avec le code : un test exige qu'ils donnent les mêmes tables ([ADR-0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md)). Chaque partie disparaîtra de cette section une fois appliquée.

### Commentaires de journée

Avec la spec [Commenter une journée en positif et en négatif](../specs/commenter-journee.md) (EX-02, EX-07). Les commentaires existants sont découpés à leurs virgules et à leurs retours à la ligne, et tous leurs éléments deviennent positifs.

```sql
CREATE TABLE daily_comment (
    day       TEXT    NOT NULL REFERENCES daily_entry (day),
    category  TEXT    NOT NULL CHECK (category IN ('positive', 'negative')),
    comment   TEXT    NOT NULL CHECK (
        comment <> '' AND instr(comment, char(10)) = 0 AND instr(comment, char(13)) = 0
    ),
    position  INTEGER NOT NULL CHECK (position > 0),
    PRIMARY KEY (day, category, comment),
    UNIQUE (day, category, position)
) STRICT, WITHOUT ROWID;

-- Détache un élément à chaque tour, jusqu'à ce que `rest` soit vide.
WITH RECURSIVE piece (day, place, comment, rest) AS (
    SELECT day, 0, '', replace(replace(comment, char(13), ','), char(10), ',') || ','
    FROM daily_entry
    WHERE comment IS NOT NULL
    UNION ALL
    SELECT
        day,
        place + 1,
        -- Tabulation, espace et espace insécable.
        trim(substr(rest, 1, instr(rest, ',') - 1), char(9, 32, 160)),
        substr(rest, instr(rest, ',') + 1)
    FROM piece
    WHERE rest <> ''
),
kept (day, comment, place) AS (
    SELECT day, comment, min(place) FROM piece WHERE comment <> '' GROUP BY day, comment
)
INSERT INTO daily_comment (day, category, comment, position)
SELECT day, 'positive', comment, row_number() OVER (PARTITION BY day ORDER BY place)
FROM kept;

ALTER TABLE daily_entry DROP COLUMN comment;

-- Un commentaire fait seulement de virgules ne laisse rien à sa journée.
DELETE FROM daily_entry
WHERE NOT EXISTS (SELECT 1 FROM daily_value WHERE day = daily_entry.day)
    AND NOT EXISTS (SELECT 1 FROM daily_comment WHERE day = daily_entry.day);
```

### Commentaires de période

Avec la spec « Lire les commentaires des journées dans les résumés » (EX-09, retirée). Les commentaires enregistrés sont effacés avec la table, comme décidé par le développeur : la copie faite par `update-database` les contient encore.

```sql
DROP TABLE period_comment;
```

## Vérifications

Faites le 2026-12-27 avec SQLite 3.45.1, sur des bases en mémoire :

- Le script s'exécute, et l'exemple de EX-05 donne bien 17,5.
- Les 24 cas interdits essayés sont refusés, dont `12;5` comme nombre, un 30 février, une semaine qui commence un mardi et la suppression d'une mesure qui sert de poids.
- L'historique réel du tableur a été chargé : 1 105 journées et 49 795 valeurs. Seules 3 valeurs sont refusées, toutes mal tapées.
- Sur 8 899 résumés comparés au tableur, 8 869 sont identiques. Les 30 écarts viennent du tableur : formules erronées, ou zéro affiché pour une période sans donnée.
- Tous les résumés hebdomadaires de l'historique se calculent en moins de 0,1 seconde : les recalculer à la demande ne pose pas de problème de vitesse.

Faites le 2026-12-28 avec SQLite 3.45.1, pour les couleurs et les seuils, sur des bases en mémoire :

- 105 cas ont été essayés : toutes les combinaisons de seuils présents, absents, égaux ou décroissants, des couleurs permises et inconnues, et des réglages sur une mesure de type texte. Chacun est accepté ou refusé comme prévu.
- Les six colonnes ont été ajoutées à une copie en mémoire de la base réelle : le nombre de lignes de `measure`, `measure_summary`, `daily_entry` et `daily_value` est inchangé, et le contrôle d'intégrité réussit.
- Le gris a été ajouté à une copie en mémoire de la base réelle : le contenu de toutes les tables est identique, couleurs comprises, et les contrôles d'intégrité et de clés étrangères réussissent. SQLite ne sait pas modifier le contrôle d'une colonne : les trois colonnes de couleur sont donc remplacées.

Faites le 2026-12-31 avec SQLite 3.45.1, pour l'évolution des commentaires, sur des bases en mémoire :

- Un jeu fictif donne les commentaires attendus : plusieurs éléments, doublons, espaces, retours à la ligne, et commentaire fait seulement de virgules.
- Les 13 cas interdits essayés sont refusés, dont un doublon dans une liste, une position déjà prise, une catégorie inconnue et un retour à la ligne. Le même texte est accepté dans les deux listes d'une journée.
- Sur une copie en mémoire de la base réelle, les 754 commentaires de journée donnent 1 779 éléments, les mêmes que ceux d'un découpage fait à part en Python. Les 1 108 journées sont toujours là, le contenu des autres tables est identique, et les contrôles d'intégrité et de clés étrangères réussissent.
- La suppression de `period_comment` ne change aucune autre table.
