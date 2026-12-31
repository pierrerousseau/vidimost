-- Schéma de Vidimost, pour SQLite 3.37 ou plus.
-- Décrit l'état voulu ; voir docs/datamodel/mpd.md.
-- À chaque connexion : PRAGMA foreign_keys = ON;

CREATE TABLE measure_group (
    id        INTEGER PRIMARY KEY,
    name      TEXT    NOT NULL UNIQUE CHECK (length(name) BETWEEN 1 AND 50),
    position  INTEGER NOT NULL CHECK (position > 0)
) STRICT;

CREATE TABLE measure (
    id          INTEGER PRIMARY KEY,
    group_id    INTEGER NOT NULL REFERENCES measure_group (id),
    name        TEXT    NOT NULL CHECK (length(name) BETWEEN 1 AND 50),
    position    INTEGER NOT NULL CHECK (position > 0),
    is_tracked  INTEGER NOT NULL DEFAULT 1 CHECK (is_tracked IN (0, 1)),
    value_type  TEXT    NOT NULL CHECK (value_type IN ('number', 'text')),
    unit        TEXT    CHECK (length(unit) BETWEEN 1 AND 10),
    decimals    INTEGER CHECK (decimals >= 0),
    weight_id   INTEGER CHECK (weight_id <> id),
    low_threshold REAL
        CHECK (low_threshold IS NULL OR value_type = 'number'),
    middle_threshold REAL
        CHECK (middle_threshold IS NULL OR value_type = 'number')
        CHECK (low_threshold < middle_threshold),
    high_threshold REAL
        CHECK (high_threshold IS NULL OR value_type = 'number')
        CHECK (low_threshold < high_threshold)
        CHECK (middle_threshold < high_threshold),
    low_color TEXT CHECK (
        low_color IS NULL
        OR (value_type = 'number' AND low_color IN ('red', 'orange', 'yellow', 'green', 'blue', 'gray'))
    ),
    middle_color TEXT CHECK (
        middle_color IS NULL
        OR (value_type = 'number' AND middle_color IN ('red', 'orange', 'yellow', 'green', 'blue', 'gray'))
    ),
    high_color TEXT CHECK (
        high_color IS NULL
        OR (value_type = 'number' AND high_color IN ('red', 'orange', 'yellow', 'green', 'blue', 'gray'))
    ),
    UNIQUE (group_id, name),
    UNIQUE (id, value_type),
    -- Même type des deux côtés : le poids d'un nombre est un nombre.
    FOREIGN KEY (weight_id, value_type) REFERENCES measure (id, value_type),
    CHECK (
        (value_type = 'number' AND decimals IS NOT NULL)
        OR (value_type = 'text' AND unit IS NULL AND decimals IS NULL AND weight_id IS NULL)
    )
) STRICT;
CREATE INDEX measure_weight_idx ON measure (weight_id, value_type);

CREATE TABLE measure_summary (
    measure_id    INTEGER NOT NULL,
    value_type    TEXT    NOT NULL DEFAULT 'number' CHECK (value_type = 'number'),
    summary_type  TEXT    NOT NULL CHECK (summary_type IN
        ('mean', 'min', 'max', 'weighted_mean', 'change')),
    PRIMARY KEY (measure_id, summary_type),
    FOREIGN KEY (measure_id, value_type) REFERENCES measure (id, value_type) ON DELETE CASCADE
) STRICT, WITHOUT ROWID;

CREATE TABLE daily_entry (
    day  TEXT NOT NULL PRIMARY KEY CHECK (day IS date(day))
) STRICT;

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

CREATE TABLE daily_value (
    measure_id    INTEGER NOT NULL,
    value_type    TEXT    NOT NULL,
    day           TEXT    NOT NULL REFERENCES daily_entry (day),
    number_value  REAL,
    text_value    TEXT    CHECK (text_value <> ''),
    PRIMARY KEY (measure_id, day),
    -- Fige le type d'une mesure dès qu'elle a une valeur.
    FOREIGN KEY (measure_id, value_type) REFERENCES measure (id, value_type) ON DELETE CASCADE,
    CHECK (
        (value_type = 'number' AND number_value IS NOT NULL AND text_value IS NULL)
        OR (value_type = 'text' AND text_value IS NOT NULL AND number_value IS NULL)
    )
) STRICT, WITHOUT ROWID;
CREATE INDEX daily_value_day_idx ON daily_value (day);

CREATE TABLE period_comment (
    period_type  TEXT NOT NULL CHECK (period_type IN ('week', 'month', 'year')),
    start_day    TEXT NOT NULL CHECK (start_day IS date(start_day)),
    comment      TEXT NOT NULL CHECK (comment <> ''),
    PRIMARY KEY (period_type, start_day),
    CHECK (
        (period_type = 'week' AND strftime('%w', start_day) = '1')
        OR (period_type = 'month' AND strftime('%d', start_day) = '01')
        OR (period_type = 'year' AND strftime('%m-%d', start_day) = '01-01')
    )
) STRICT, WITHOUT ROWID;
