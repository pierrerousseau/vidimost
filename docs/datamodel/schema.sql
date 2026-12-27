-- Schéma de Vidimost, pour SQLite 3.37 ou plus.
-- Décrit l'état voulu ; voir docs/datamodel/mpd.md.
-- À chaque connexion : PRAGMA foreign_keys = ON;

CREATE TABLE groupe (
    id     INTEGER PRIMARY KEY,
    nom    TEXT    NOT NULL UNIQUE CHECK (length(nom) BETWEEN 1 AND 50),
    ordre  INTEGER NOT NULL CHECK (ordre > 0)
) STRICT;

CREATE TABLE mesure (
    id         INTEGER PRIMARY KEY,
    groupe_id  INTEGER NOT NULL REFERENCES groupe (id),
    nom        TEXT    NOT NULL CHECK (length(nom) BETWEEN 1 AND 50),
    ordre      INTEGER NOT NULL CHECK (ordre > 0),
    suivie     INTEGER NOT NULL DEFAULT 1 CHECK (suivie IN (0, 1)),
    type       TEXT    NOT NULL CHECK (type IN ('nombre', 'texte')),
    unite      TEXT    CHECK (length(unite) BETWEEN 1 AND 10),
    decimales  INTEGER CHECK (decimales >= 0),
    poids_id   INTEGER CHECK (poids_id <> id),
    UNIQUE (groupe_id, nom),
    UNIQUE (id, type),
    -- Même type des deux côtés : le poids d'un nombre est un nombre.
    FOREIGN KEY (poids_id, type) REFERENCES mesure (id, type),
    CHECK (
        (type = 'nombre' AND decimales IS NOT NULL)
        OR (type = 'texte' AND unite IS NULL AND decimales IS NULL AND poids_id IS NULL)
    )
) STRICT;
CREATE INDEX mesure_poids_idx ON mesure (poids_id, type);

CREATE TABLE resume_choisi (
    mesure_id    INTEGER NOT NULL,
    type_mesure  TEXT    NOT NULL DEFAULT 'nombre' CHECK (type_mesure = 'nombre'),
    type_resume  TEXT    NOT NULL CHECK (type_resume IN
        ('moyenne', 'minimum', 'maximum', 'moyenne pondérée', 'progression')),
    PRIMARY KEY (mesure_id, type_resume),
    FOREIGN KEY (mesure_id, type_mesure) REFERENCES mesure (id, type) ON DELETE CASCADE
) STRICT, WITHOUT ROWID;

CREATE TABLE journee (
    jour         TEXT NOT NULL PRIMARY KEY CHECK (jour IS date(jour)),
    commentaire  TEXT CHECK (commentaire <> '')
) STRICT;

CREATE TABLE valeur (
    mesure_id    INTEGER NOT NULL,
    type_mesure  TEXT    NOT NULL,
    jour         TEXT    NOT NULL REFERENCES journee (jour),
    nombre       REAL,
    texte        TEXT    CHECK (texte <> ''),
    PRIMARY KEY (mesure_id, jour),
    -- Fige le type d'une mesure dès qu'elle a une valeur.
    FOREIGN KEY (mesure_id, type_mesure) REFERENCES mesure (id, type) ON DELETE CASCADE,
    CHECK (
        (type_mesure = 'nombre' AND nombre IS NOT NULL AND texte IS NULL)
        OR (type_mesure = 'texte' AND texte IS NOT NULL AND nombre IS NULL)
    )
) STRICT, WITHOUT ROWID;
CREATE INDEX valeur_jour_idx ON valeur (jour);

CREATE TABLE commentaire_periode (
    type_periode  TEXT NOT NULL CHECK (type_periode IN ('semaine', 'mois', 'année')),
    debut         TEXT NOT NULL CHECK (debut IS date(debut)),
    commentaire   TEXT NOT NULL CHECK (commentaire <> ''),
    PRIMARY KEY (type_periode, debut),
    CHECK (
        (type_periode = 'semaine' AND strftime('%w', debut) = '1')
        OR (type_periode = 'mois' AND strftime('%d', debut) = '01')
        OR (type_periode = 'année' AND strftime('%m-%d', debut) = '01-01')
    )
) STRICT, WITHOUT ROWID;
