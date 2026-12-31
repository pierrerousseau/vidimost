-- Remplace le commentaire d'une journée par deux listes, positive et négative (EX-02) ;
-- voir docs/datamodel/mpd.md. Chaque ancien commentaire est découpé à ses virgules et à
-- ses retours à la ligne, et tous ses éléments deviennent positifs.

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
