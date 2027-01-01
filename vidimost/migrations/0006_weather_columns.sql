-- Mesure qui reçoit chaque colonne d'un fichier Open-Meteo ; voir docs/datamodel/mpd.md.
-- Au départ, aucune colonne n'est importée.

ALTER TABLE measure ADD COLUMN weather_column TEXT CHECK (
    weather_column IS NULL
    OR (value_type = 'number' AND weather_column IN (
        'weather_code', 'sunshine_duration', 'temperature_2m_mean', 'temperature_2m_max',
        'temperature_2m_min', 'precipitation_sum', 'precipitation_hours'
    ))
);
CREATE UNIQUE INDEX measure_weather_column_idx ON measure (weather_column);
