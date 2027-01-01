import sqlite3
from collections.abc import Sequence
from datetime import date

import pytest

from vidimost.errors import SpreadsheetError, WeatherFileError
from vidimost.history import History
from vidimost.importer import find_additions, import_history, import_weather
from vidimost.open_meteo import Weather
from vidimost.repository import (
    ImportedMeasure,
    ImportRejection,
    WeatherColumn,
    list_day_comments,
    list_days,
    list_groups,
    list_measure_values,
    list_measures,
    list_weather_measures,
    replace_weather_measures,
)

# Un vendredi, puis un samedi.
FRIDAY = date(2026, 3, 13)
SATURDAY = date(2026, 3, 14)


def make_measure(
    name: str,
    values: Sequence[tuple[date, float | str]],
    group_name: str = "sport",
) -> ImportedMeasure:
    is_text = any(isinstance(value, str) for _, value in values)
    return {
        "group_name": group_name,
        "name": name,
        "value_type": "text" if is_text else "number",
        "decimals": None if is_text else 1,
        "values": values,
    }


def make_history(
    *measures: ImportedMeasure,
    comments: Sequence[tuple[date, list[str]]] = (),
) -> History:
    return {
        "measures": list(measures),
        "comments": list(comments),
        "rejections": [],
    }


HISTORY = make_history(
    make_measure("température", [(FRIDAY, 12.5), (SATURDAY, 0.0)], "météo"),
    make_measure("ciel", [(SATURDAY, "gris")], "météo"),
    make_measure("pas", [(SATURDAY, 7500.0)]),
    comments=[(date(2026, 3, 12), ["repos"]), (SATURDAY, ["Lyon", "genou"])],
)


def dump(connection: sqlite3.Connection) -> list[str]:
    return list(connection.iterdump())


@pytest.fixture
def existing_connection(connection: sqlite3.Connection) -> sqlite3.Connection:
    """Base où « sport / pas » a déjà ses réglages et une valeur."""
    _ = connection.executescript(
        """
        INSERT INTO measure_group (id, name, position) VALUES (7, 'sport', 1);
        INSERT INTO measure (id, group_id, name, position, value_type, unit, decimals)
        VALUES (5, 7, 'pas', 1, 'number', 'pas', 3);
        INSERT INTO daily_entry (day) VALUES ('2026-03-13');
        INSERT INTO daily_comment (day, category, comment, position)
        VALUES ('2026-03-13', 'negative', 'pluie', 1);
        INSERT INTO daily_value (measure_id, value_type, day, number_value)
        VALUES (5, 'number', '2026-03-13', 100);
        """
    )
    return connection


def test_history_is_added_to_an_empty_database(connection: sqlite3.Connection) -> None:
    assert import_history(connection, HISTORY) == {
        "groups": 2,
        "measures": 3,
        "days": 3,
        "values": 4,
        "comments": 3,
        "rejections": [],
    }
    assert [group["name"] for group in list_groups(connection)] == ["météo", "sport"]
    measures = list_measures(connection)
    ids = {measure["name"]: measure["id"] for measure in measures}
    assert {
        name: list_measure_values(connection, measure_id)
        for name, measure_id in ids.items()
    } == {
        "température": {FRIDAY: 12.5, SATURDAY: 0.0},
        "ciel": {SATURDAY: "gris"},
        "pas": {SATURDAY: 7500.0},
    }
    assert list_days(connection) == {date(2026, 3, 12), FRIDAY, SATURDAY}
    assert list_day_comments(connection) == {
        date(2026, 3, 12): {"positive": ["repos"], "negative": []},
        SATURDAY: {"positive": ["Lyon", "genou"], "negative": []},
    }


def test_new_measures_follow_the_sheet(connection: sqlite3.Connection) -> None:
    _ = import_history(connection, HISTORY)
    rows = [
        (measure["name"], measure["value_type"], measure["unit"], measure["decimals"])
        for group in list_groups(connection)
        for measure in list_measures(connection)
        if measure["group_id"] == group["id"]
    ]
    assert rows == [
        ("température", "number", None, 1),
        ("ciel", "text", None, None),
        ("pas", "number", None, 1),
    ]


def test_second_import_changes_nothing(connection: sqlite3.Connection) -> None:
    _ = import_history(connection, HISTORY)
    before = dump(connection)
    assert import_history(connection, HISTORY) == {
        "groups": 0,
        "measures": 0,
        "days": 0,
        "values": 0,
        "comments": 0,
        "rejections": [],
    }
    assert dump(connection) == before


def test_existing_measure_is_filled_and_keeps_its_settings(
    existing_connection: sqlite3.Connection,
) -> None:
    report = import_history(
        existing_connection,
        make_history(make_measure("pas", [(SATURDAY, 7500.0)])),
    )
    assert (report["groups"], report["measures"], report["values"]) == (0, 0, 1)
    assert list_measures(existing_connection) == [
        {
            "id": 5,
            "group_id": 7,
            "name": "pas",
            "value_type": "number",
            "unit": "pas",
            "decimals": 3,
        }
    ]
    assert list_measure_values(existing_connection, 5) == {
        FRIDAY: 100.0,
        SATURDAY: 7500.0,
    }


def test_different_content_is_kept_and_listed(
    existing_connection: sqlite3.Connection,
) -> None:
    before = dump(existing_connection)
    report = import_history(
        existing_connection,
        make_history(make_measure("pas", [(FRIDAY, 12.5)])),
    )
    assert report["rejections"] == [
        {
            "moment": "13/03/2026",
            "column": "sport / pas",
            "content": "12,5",
            "reason": "Vidimost garde déjà un autre contenu : « 100 ».",
        }
    ]
    assert dump(existing_connection) == before


@pytest.mark.parametrize(
    ("comments", "missing"),
    [
        (["pluie"], []),
        (["mer"], []),
        # Dans un autre ordre, et pris dans les deux listes.
        (["pluie", "mer"], []),
        (["Lyon", "pluie", "genou"], ["Lyon", "genou"]),
    ],
)
def test_only_comments_missing_from_both_lists_are_listed(
    existing_connection: sqlite3.Connection, comments: list[str], missing: list[str]
) -> None:
    existing_connection.executescript(
        """
        INSERT INTO daily_comment (day, category, comment, position)
        VALUES ('2026-03-13', 'positive', 'mer', 1);
        """
    ).close()
    before = dump(existing_connection)
    report = import_history(
        existing_connection, make_history(comments=[(FRIDAY, comments)])
    )
    assert report["comments"] == 0
    assert report["rejections"] == [
        {
            "moment": "13/03/2026",
            "column": "jours / commentaire",
            "content": comment,
            "reason": "Vidimost garde déjà d'autres commentaires pour cette journée.",
        }
        for comment in missing
    ]
    assert dump(existing_connection) == before


def test_day_repeated_in_the_sheet_keeps_its_first_comments(
    connection: sqlite3.Connection,
) -> None:
    comments = [(FRIDAY, ["Lyon", "genou"]), (FRIDAY, ["genou", "pluie"])]
    report = import_history(connection, make_history(comments=comments))
    assert report["comments"] == 2
    assert [rejection["content"] for rejection in report["rejections"]] == ["pluie"]
    assert list_day_comments(connection) == {
        FRIDAY: {"positive": ["Lyon", "genou"], "negative": []}
    }


def test_day_repeated_in_the_sheet_keeps_its_first_value(
    connection: sqlite3.Connection,
) -> None:
    values = [(FRIDAY, 1.0), (FRIDAY, 1.0), (FRIDAY, 2.0)]
    report = import_history(connection, make_history(make_measure("pas", values)))
    assert report["values"] == 1
    assert [rejection["content"] for rejection in report["rejections"]] == ["2"]


def test_rejections_of_the_sheet_are_reported_too(
    connection: sqlite3.Connection,
) -> None:
    history = make_history()
    history["rejections"].append(
        {"moment": "x", "column": "x", "content": "x", "reason": "x"}
    )
    assert import_history(connection, history)["rejections"] == history["rejections"]


def test_measure_of_another_type_refuses_everything(
    existing_connection: sqlite3.Connection,
) -> None:
    before = dump(existing_connection)
    history = make_history(
        make_measure("vélo", [(FRIDAY, 1.0)]), make_measure("pas", [(FRIDAY, "peu")])
    )
    with pytest.raises(SpreadsheetError) as raised:
        _ = import_history(existing_connection, history)
    assert str(raised.value) == (
        "La mesure « sport / pas » est de type nombre dans Vidimost, "
        "et de type texte dans le tableur."
    )
    assert dump(existing_connection) == before


def test_error_while_saving_leaves_the_database_unchanged(
    connection: sqlite3.Connection,
) -> None:
    before = dump(connection)
    # La base refuse un commentaire vide, après avoir reçu tout le reste.
    history = make_history(
        make_measure("pas", [(FRIDAY, 1.0)]), comments=[(FRIDAY, [""])]
    )
    with pytest.raises(sqlite3.IntegrityError):
        _ = import_history(connection, history)
    assert dump(connection) == before


def test_find_additions_leaves_its_arguments_alone() -> None:
    known = {1: "a"}
    assert find_additions(known, [(1, "a"), (2, "b")]) == ({2: "b"}, [])
    assert known == {1: "a"}


WEATHER: Weather = {
    "values": {
        "sunshine_duration": [(FRIDAY, 2.5), (SATURDAY, 0.0)],
        "weather_code": [(SATURDAY, 30.0)],
    },
    "rejections": [],
}
WEATHER_MEASURES: dict[WeatherColumn, int] = {"sunshine_duration": 1, "weather_code": 2}


@pytest.fixture
def weather_connection(connection: sqlite3.Connection) -> sqlite3.Connection:
    """Base où le vendredi a déjà un commentaire et la valeur d'une autre mesure."""
    _ = connection.executescript(
        """
        INSERT INTO measure_group (id, name, position) VALUES (1, 'météo', 1);
        INSERT INTO measure (id, group_id, name, position, value_type, decimals)
        VALUES
            (1, 1, 'soleil', 1, 'number', 1), (2, 1, 'temps', 2, 'number', 0),
            (3, 1, 'pas', 3, 'number', 0), (4, 1, 'ciel', 4, 'text', NULL);
        INSERT INTO daily_entry (day) VALUES ('2026-03-13');
        INSERT INTO daily_comment (day, category, comment, position)
        VALUES ('2026-03-13', 'negative', 'genou', 1);
        INSERT INTO daily_value (measure_id, value_type, day, number_value)
        VALUES (3, 'number', '2026-03-13', 7500);
        """
    )
    return connection


def test_weather_completes_days_without_touching_the_rest(
    weather_connection: sqlite3.Connection,
) -> None:
    assert import_weather(weather_connection, WEATHER, WEATHER_MEASURES) == {
        "days": 1,
        "values": 3,
        "rejections": [],
    }
    assert {
        measure["name"]: list_measure_values(weather_connection, measure["id"])
        for measure in list_measures(weather_connection)
    } == {
        "soleil": {FRIDAY: 2.5, SATURDAY: 0.0},
        "temps": {SATURDAY: 30.0},
        "pas": {FRIDAY: 7500.0},
        "ciel": {},
    }
    assert list_day_comments(weather_connection) == {
        FRIDAY: {"positive": [], "negative": ["genou"]}
    }
    assert list_weather_measures(weather_connection) == WEATHER_MEASURES


def test_second_weather_import_changes_nothing(
    weather_connection: sqlite3.Connection,
) -> None:
    _ = import_weather(weather_connection, WEATHER, WEATHER_MEASURES)
    before = dump(weather_connection)
    assert import_weather(weather_connection, WEATHER, WEATHER_MEASURES) == {
        "days": 0,
        "values": 0,
        "rejections": [],
    }
    assert dump(weather_connection) == before


def test_different_weather_is_listed_after_what_the_file_rejected(
    weather_connection: sqlite3.Connection,
) -> None:
    _ = import_weather(weather_connection, WEATHER, WEATHER_MEASURES)
    unreadable: ImportRejection = {
        "moment": "2026-03-12",
        "column": "code de temps",
        "content": "?",
        "reason": "illisible",
    }
    other: Weather = {
        "values": {"sunshine_duration": [(FRIDAY, 3.1), (SATURDAY, 0.0)]},
        "rejections": [unreadable],
    }
    report = import_weather(weather_connection, other, WEATHER_MEASURES)
    assert report == {
        "days": 0,
        "values": 0,
        "rejections": [
            unreadable,
            {
                "moment": "2026-03-13",
                "column": "durée de soleil",
                "content": "3,1",
                "reason": "Vidimost garde déjà un autre contenu : « 2,5 ».",
            },
        ],
    }
    assert list_measure_values(weather_connection, 1)[FRIDAY] == 2.5


def test_day_without_any_weather_is_not_created(
    weather_connection: sqlite3.Connection,
) -> None:
    empty: Weather = {"values": {"weather_code": []}, "rejections": []}
    report = import_weather(weather_connection, empty, {"weather_code": 2})
    assert report == {"days": 0, "values": 0, "rejections": []}
    assert list_days(weather_connection) == {FRIDAY}


def test_weather_choice_is_kept_for_a_column_missing_from_the_file(
    weather_connection: sqlite3.Connection,
) -> None:
    measure_ids: dict[WeatherColumn, int] = {**WEATHER_MEASURES, "precipitation_sum": 3}
    _ = import_weather(weather_connection, WEATHER, measure_ids)
    assert list_weather_measures(weather_connection) == measure_ids


@pytest.mark.parametrize("measure_id", [4, 99])
def test_weather_refuses_a_text_or_deleted_measure(
    weather_connection: sqlite3.Connection, measure_id: int
) -> None:
    before = dump(weather_connection)
    measure_ids: dict[WeatherColumn, int] = {
        **WEATHER_MEASURES,
        "precipitation_sum": measure_id,
    }
    with pytest.raises(WeatherFileError, match="n'existe plus, ou n'est pas"):
        _ = import_weather(weather_connection, WEATHER, measure_ids)
    assert dump(weather_connection) == before


def test_error_while_saving_the_weather_keeps_the_former_choices(
    weather_connection: sqlite3.Connection,
) -> None:
    replace_weather_measures(weather_connection, {"precipitation_sum": 3})
    # L'erreur survient après l'enregistrement des choix et des journées.
    _ = weather_connection.executescript(
        """
        CREATE TRIGGER failure BEFORE INSERT ON daily_value
        BEGIN SELECT RAISE(ABORT, 'panne'); END;
        """
    )
    before = dump(weather_connection)
    with pytest.raises(sqlite3.IntegrityError, match="panne"):
        _ = import_weather(weather_connection, WEATHER, WEATHER_MEASURES)
    assert dump(weather_connection) == before
    assert list_weather_measures(weather_connection) == {"precipitation_sum": 3}
