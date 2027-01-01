# Modèle physique de données

Statut : validé · Mis à jour le 2027-01-01

S'appuie sur le [MCD](mcd.md) et le [dictionnaire de données](dd.md). Le script est dans [schema.sql](schema.sql), auquel il manque encore `weather_column` : voir l'[évolution à appliquer](#évolution-à-appliquer).

SGBD : SQLite 3.37 ou plus ([ADR-0004](../adr/0004-stocker-les-donnees-dans-sqlite.md)), en SQL direct ([ADR-0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md)).

Les noms et les valeurs codées sont en anglais, comme tout le code. L'interface les affiche en français.

## Modèle logique

Clé primaire en gras, clé étrangère précédée de #.

- measure_group (**id**, name, position)
- measure (**id**, #group_id, name, position, is_tracked, value_type, unit, decimals, #weight_id, low_color, middle_color, high_color, low_threshold, middle_threshold, high_threshold, weather_column)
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
        TEXT weather_column UK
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
| colonne-météo | measure.weather_column |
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
| colonne-météo | code de temps, durée de soleil, température moyenne, température maximale, température minimale, précipitations, durée de précipitations | `weather_code`, `sunshine_duration`, `temperature_2m_mean`, `temperature_2m_max`, `temperature_2m_min`, `precipitation_sum`, `precipitation_hours` : les noms d'Open-Meteo, sans l'unité |
| couleur-basse, couleur-milieu, couleur-haute | rouge, orange, jaune, vert, bleu, gris | `red`, `orange`, `yellow`, `green`, `blue`, `gray` |
| type-mesure | nombre, texte | `number`, `text` |
| type-résumé | moyenne, minimum, maximum, moyenne pondérée, progression | `mean`, `min`, `max`, `weighted_mean`, `change` |

## Écarts avec le MCD

- **Résumé n'a pas de table.** L'entité ne contient que son identifiant, pris dans une liste fixe de cinq valeurs. Un contrôle sur `summary_type` suffit.
- **Commentaire et Catégorie n'ont pas de table.** Ces deux entités ne contiennent que leur identifiant : le texte et la catégorie sont écrits directement dans `daily_comment`, qui traduit Noter. Un contrôle limite `category` à ses deux valeurs.
- **Colonne météo n'a pas de table.** Comme Résumé, l'entité ne contient que son identifiant, pris dans une liste fixe. Recevoir, qui a un maximum de 1 des deux côtés, devient donc une colonne facultative et unique de `measure`. La base réserve ainsi le lien aux mesures de type nombre, et l'efface avec la mesure, sans règle de plus.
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
- Refuser plus de 10 décimales affichées, et plus de 15 chiffres pour une valeur ou un seuil : la base accepterait les deux.
- Avant d'enregistrer de nouvelles destinations pour la météo, vider `weather_column` pour toutes les mesures, dans la même transaction : la base refuse sinon d'échanger les colonnes de deux mesures.
- Convertir les valeurs d'un relevé météo avant de les enregistrer, et écarter les journées en cours et futures.
- Calculer les échelles et les nuances à l'affichage, à partir des couleurs, des seuils et des valeurs.
- Calculer le numéro ISO d'une semaine en Python : SQLite ne le fournit qu'à partir de la version 3.46. Le lundi d'une semaine s'obtient en SQL avec `date(day, 'weekday 0', '-6 days')`.

## Évolution à appliquer

`schema.sql` et la migration changeront ensemble, avec le code : un test exige qu'ils donnent les mêmes tables ([ADR-0006](../adr/0006-acceder-aux-donnees-en-sql-direct.md)). Cette section disparaîtra alors.

La destination de la météo sera ajoutée avec la spec [Importer la météo depuis un fichier Open-Meteo](../specs/importer-open-meteo.md). Au départ, aucune mesure ne reçoit de colonne.

```sql
ALTER TABLE measure ADD COLUMN weather_column TEXT CHECK (
    weather_column IS NULL
    OR (value_type = 'number' AND weather_column IN (
        'weather_code', 'sunshine_duration', 'temperature_2m_mean', 'temperature_2m_max',
        'temperature_2m_min', 'precipitation_sum', 'precipitation_hours'
    ))
);
CREATE UNIQUE INDEX measure_weather_column_idx ON measure (weather_column);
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

Faites le 2027-01-01 avec SQLite 3.45.1, pour la destination de la météo, sur des bases en mémoire :

- Les sept colonnes sont acceptées, chacune pour une mesure, et plusieurs mesures peuvent n'en recevoir aucune.
- Les 6 cas interdits essayés sont refusés : colonne inconnue, texte vide, colonne déjà prise, mesure de type texte, passage au type texte d'une mesure qui reçoit une colonne, et échange de deux colonnes sans les vider d'abord.
- Supprimer une mesure libère sa colonne, qu'une autre peut alors recevoir.
- Sur une copie en mémoire de la base réelle, le contenu de toutes les tables est identique après l'évolution, et les contrôles d'intégrité et de clés étrangères réussissent.
