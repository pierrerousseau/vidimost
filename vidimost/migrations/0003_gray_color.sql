-- Ajoute le gris aux couleurs (EX-10) ; voir docs/datamodel/mpd.md.
-- SQLite ne modifie pas le contrôle d'une colonne : chacune est remplacée par une
-- nouvelle, qui reprend ses couleurs.

ALTER TABLE measure ADD COLUMN new_low_color TEXT CHECK (
    new_low_color IS NULL
    OR (value_type = 'number' AND new_low_color IN ('red', 'orange', 'yellow', 'green', 'blue', 'gray'))
);
ALTER TABLE measure ADD COLUMN new_middle_color TEXT CHECK (
    new_middle_color IS NULL
    OR (value_type = 'number' AND new_middle_color IN ('red', 'orange', 'yellow', 'green', 'blue', 'gray'))
);
ALTER TABLE measure ADD COLUMN new_high_color TEXT CHECK (
    new_high_color IS NULL
    OR (value_type = 'number' AND new_high_color IN ('red', 'orange', 'yellow', 'green', 'blue', 'gray'))
);
UPDATE measure SET
    new_low_color = low_color,
    new_middle_color = middle_color,
    new_high_color = high_color;
ALTER TABLE measure DROP COLUMN low_color;
ALTER TABLE measure DROP COLUMN middle_color;
ALTER TABLE measure DROP COLUMN high_color;
ALTER TABLE measure RENAME COLUMN new_low_color TO low_color;
ALTER TABLE measure RENAME COLUMN new_middle_color TO middle_color;
ALTER TABLE measure RENAME COLUMN new_high_color TO high_color;
