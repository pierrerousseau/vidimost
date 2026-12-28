-- Couleurs et seuils des valeurs hautes et basses (EX-10) ; voir docs/datamodel/mpd.md.
-- Une couleur absente est blanche ; un seuil absent suit les valeurs de la mesure.

ALTER TABLE measure ADD COLUMN low_color TEXT CHECK (
    low_color IS NULL
    OR (value_type = 'number' AND low_color IN ('red', 'orange', 'yellow', 'green', 'blue'))
);
ALTER TABLE measure ADD COLUMN middle_color TEXT CHECK (
    middle_color IS NULL
    OR (value_type = 'number' AND middle_color IN ('red', 'orange', 'yellow', 'green', 'blue'))
);
ALTER TABLE measure ADD COLUMN high_color TEXT CHECK (
    high_color IS NULL
    OR (value_type = 'number' AND high_color IN ('red', 'orange', 'yellow', 'green', 'blue'))
);
ALTER TABLE measure ADD COLUMN low_threshold REAL
    CHECK (low_threshold IS NULL OR value_type = 'number');
ALTER TABLE measure ADD COLUMN middle_threshold REAL
    CHECK (middle_threshold IS NULL OR value_type = 'number')
    CHECK (low_threshold < middle_threshold);
ALTER TABLE measure ADD COLUMN high_threshold REAL
    CHECK (high_threshold IS NULL OR value_type = 'number')
    CHECK (low_threshold < high_threshold)
    CHECK (middle_threshold < high_threshold);
