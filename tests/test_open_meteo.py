from collections.abc import Sequence
from datetime import date
from io import BytesIO

import pytest

from tests.weather import PLACE, make_weather_file
from vidimost.errors import WeatherFileError
from vidimost.open_meteo import (
    WEATHER_TITLES,
    Weather,
    match_columns,
    parse_weather,
    read_weather_table,
)
from vidimost.repository import WeatherColumn

TODAY = date(2026, 3, 15)
DAY = date(2026, 3, 14)
DAILY_TABLE = ["time,sunshine_duration (s)", "2026-03-14,3600.00"]


def join_lines(*lines: str) -> BytesIO:
    return BytesIO("\n".join(lines).encode())


def test_table_is_read_with_its_line_numbers() -> None:
    file = make_weather_file(
        ["sunshine_duration (s)"], ["2026-03-13", "0.00"], ["2026-03-14", "3600.00"]
    )
    assert read_weather_table(file) == {
        "titles": ["time", "sunshine_duration (s)"],
        "lines": [(5, ["2026-03-13", "0.00"]), (6, ["2026-03-14", "3600.00"])],
    }


def test_table_does_not_depend_on_how_lines_end() -> None:
    text = make_weather_file(["sunshine_duration (s)"], ["2026-03-14", "1"]).read()
    expected = read_weather_table(BytesIO(text))
    for variant in (
        text.replace(b"\n", b"\r\n"),
        text + b"\n\n",
        # Marque ajoutée par certains tableurs.
        b"\xef\xbb\xbf" + text,
    ):
        assert read_weather_table(BytesIO(variant)) == expected


def test_unreadable_day_does_not_refuse_the_file() -> None:
    file = make_weather_file([], ["hier"], ["2026-03-14"])
    assert read_weather_table(file)["lines"] == [(5, ["hier"]), (6, ["2026-03-14"])]


@pytest.mark.parametrize(
    ("file", "message"),
    [
        (BytesIO(), "ne vient pas d'Open-Meteo"),
        (BytesIO(b"\n\n"), "ne vient pas d'Open-Meteo"),
        (join_lines("date;pas", "2026-03-14;12"), "ne vient pas d'Open-Meteo"),
        # Un tableau seul peut venir de n'importe quel programme.
        (join_lines(*DAILY_TABLE), "ne vient pas d'Open-Meteo"),
        # Un tableur est une archive ZIP, et non du texte.
        (BytesIO(b"PK\x03\x04\xff\xfe"), "n'est pas un fichier .csv lisible"),
        (
            join_lines(*PLACE, "1.0,1.0,0.0,0,GMT,GMT", "", *DAILY_TABLE),
            "plusieurs lieux",
        ),
        (join_lines(*PLACE), "un seul tableau, par jour"),
        # Heure par heure, puis par jour : Open-Meteo réunit les deux sur demande.
        (
            join_lines(
                *(*PLACE, "", "time,temperature_2m (°C)", "2026-03-14T00:00,8.1"),
                *("", *DAILY_TABLE),
            ),
            "un seul tableau, par jour",
        ),
        (join_lines(*PLACE, "", "day,rain (mm)", "1,2"), "un seul tableau, par jour"),
        (make_weather_file([], ["2026-03-14T00:00"]), "aucune journée"),
        (make_weather_file(["sunshine_duration (s)"]), "aucune journée"),
    ],
)
def test_other_files_are_refused(file: BytesIO, message: str) -> None:
    with pytest.raises(WeatherFileError, match=message):
        _ = read_weather_table(file)


def test_columns_are_found_in_any_order() -> None:
    titles = ["time", *reversed(WEATHER_TITLES.values())]
    match = match_columns(titles, WEATHER_TITLES)
    assert {name: titles[index] for name, index in match["indexes"].items()} == (
        WEATHER_TITLES
    )
    assert match["missing"] == match["unused"] == []


def test_columns_left_out_are_named() -> None:
    titles = ["time", "precipitation_sum (mm)", "wind_speed_10m_max (km/h)"]
    assert match_columns(titles, ["sunshine_duration"]) == {
        "indexes": {},
        "missing": ["sunshine_duration"],
        "unused": ["precipitation_sum (mm)", "wind_speed_10m_max (km/h)"],
    }


@pytest.mark.parametrize("title", ["temperature_2m_max (°F)", "temperature_2m_max"])
def test_another_unit_is_refused_only_for_a_wanted_column(title: str) -> None:
    titles = ["time", title]
    with pytest.raises(WeatherFileError) as error:
        _ = match_columns(titles, ["temperature_2m_max"])
    assert str(error.value) == (
        f"Le fichier a une colonne « {title} », "
        + "au lieu de « temperature_2m_max (°C) »."
    )
    assert match_columns(titles, ["weather_code"])["unused"] == [title]


def test_repeated_column_is_refused() -> None:
    title = WEATHER_TITLES["weather_code"]
    with pytest.raises(WeatherFileError, match="plusieurs colonnes « weather_code »"):
        _ = match_columns(["time", title, title], ["weather_code"])


def parse_lines(names: Sequence[WeatherColumn], *lines: Sequence[str]) -> Weather:
    titles = [WEATHER_TITLES[name] for name in names]
    table = read_weather_table(make_weather_file(titles, *lines))
    return parse_weather(table, match_columns(table["titles"], names)["indexes"], TODAY)


@pytest.mark.parametrize(
    ("name", "text", "expected"),
    [
        ("sunshine_duration", "9000.00", 2.5),
        ("sunshine_duration", "12000.00", 3.3),
        ("sunshine_duration", "0.00", 0),
        # 1,25 h et 1,35 h : la moitié s'arrondit toujours vers le haut.
        ("sunshine_duration", "4500.00", 1.3),
        ("sunshine_duration", "4860.00", 1.4),
        ("weather_code", "0", 0),
        ("weather_code", "1", 10),
        ("weather_code", "2", 20),
        ("weather_code", "3", 30),
        ("weather_code", "61", 61),
        # Seuls les codes de temps changent.
        ("precipitation_hours", "3.0", 3),
        ("precipitation_sum", "2.00", 2),
        ("temperature_2m_mean", "1.0", 1),
        ("temperature_2m_max", "-0.7", -0.7),
        ("temperature_2m_min", "-12.5", -12.5),
    ],
)
def test_values_are_converted(name: WeatherColumn, text: str, expected: float) -> None:
    assert parse_lines([name], ["2026-03-14", text]) == {
        "values": {name: [(DAY, expected)]},
        "rejections": [],
    }


def test_blank_cell_is_not_zero() -> None:
    weather = parse_lines(
        ["sunshine_duration", "precipitation_sum"],
        ["2026-03-13", "", "0.00"],
        ["2026-03-14", "0.00", " "],
    )
    assert weather == {
        "values": {
            "sunshine_duration": [(DAY, 0)],
            "precipitation_sum": [(date(2026, 3, 13), 0)],
        },
        "rejections": [],
    }


def test_unreadable_cell_is_listed_and_the_rest_is_kept() -> None:
    weather = parse_lines(
        ["sunshine_duration", "weather_code"], ["2026-03-14", "NaN", "3"]
    )
    assert weather["values"] == {"sunshine_duration": [], "weather_code": [(DAY, 30)]}
    assert weather["rejections"] == [
        {
            "moment": "2026-03-14",
            "column": "durée de soleil",
            "content": "NaN",
            "reason": "« durée de soleil » attend un nombre, comme 12,5 ou -3, "
            + "et non « NaN ».",
        }
    ]


def test_today_and_later_days_are_listed_once_each() -> None:
    weather = parse_lines(
        ["sunshine_duration", "weather_code"],
        ["2026-03-14", "3600.00", "0"],
        ["2026-03-15", "3600.00", "0"],
        ["2026-03-16", "3600.00", "0"],
    )
    assert weather["values"] == {
        "sunshine_duration": [(DAY, 1)],
        "weather_code": [(DAY, 0)],
    }
    assert weather["rejections"] == [
        {
            "moment": moment,
            "column": "toutes",
            "content": "–",
            "reason": "La journée n'est pas finie : ses valeurs sont des prévisions.",
        }
        for moment in ("2026-03-15", "2026-03-16")
    ]


@pytest.mark.parametrize(
    ("line", "moment", "reason"),
    [
        (["2026-02-30", "1", "2"], "2026-02-30", "absente ou illisible"),
        (["", "1", "2"], "ligne 5", "absente ou illisible"),
        (["2026-03-13", "1"], "2026-03-13", "une case par colonne"),
        # Une virgule décimale sans guillemets coupe la valeur en deux.
        (["2026-03-13", "1", "2", "5"], "2026-03-13", "une case par colonne"),
    ],
)
def test_unusable_line_is_listed_once(
    line: list[str], moment: str, reason: str
) -> None:
    names: list[WeatherColumn] = ["precipitation_sum", "precipitation_hours"]
    weather = parse_lines(names, line, ["2026-03-14", "4", "5"])
    assert weather["values"] == {
        "precipitation_sum": [(DAY, 4)],
        "precipitation_hours": [(DAY, 5)],
    }
    (rejection,) = weather["rejections"]
    assert rejection["moment"] == moment
    assert reason in rejection["reason"]


def test_columns_that_are_not_wanted_are_not_read() -> None:
    table = read_weather_table(
        make_weather_file(
            [WEATHER_TITLES["weather_code"], "rain_sum (mm)"],
            ["2026-03-14", "61", "illisible"],
        )
    )
    weather = parse_weather(table, {"weather_code": 1}, TODAY)
    assert weather == {"values": {"weather_code": [(DAY, 61)]}, "rejections": []}
