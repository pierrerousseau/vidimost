import sqlite3
from collections.abc import Sequence
from datetime import date

import pytest

from vidimost.errors import SpreadsheetError
from vidimost.history import History
from vidimost.importer import find_additions, import_history
from vidimost.repository import (
    ImportedMeasure,
    PeriodComment,
    list_day_comments,
    list_days,
    list_groups,
    list_measure_values,
    list_measures,
    list_period_comments,
)

# Un vendredi, puis un samedi.
FRIDAY = date(2026, 3, 13)
SATURDAY = date(2026, 3, 14)
MONDAY = date(2026, 3, 9)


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
    day_comments: Sequence[tuple[date, list[str]]] = (),
    period_comments: Sequence[PeriodComment] = (),
) -> History:
    return {
        "measures": list(measures),
        "day_comments": list(day_comments),
        "period_comments": list(period_comments),
        "rejections": [],
    }


HISTORY = make_history(
    make_measure("température", [(FRIDAY, 12.5), (SATURDAY, 0.0)], "météo"),
    make_measure("ciel", [(SATURDAY, "gris")], "météo"),
    make_measure("pas", [(SATURDAY, 7500.0)]),
    day_comments=[(date(2026, 3, 12), ["repos"]), (SATURDAY, ["Lyon", "genou"])],
    period_comments=[
        {"period_type": "week", "start_day": MONDAY, "comment": "vacances"},
        {"period_type": "month", "start_day": date(2026, 3, 1), "comment": "mer"},
    ],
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
        "comments": 5,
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
    assert list_period_comments(connection) == {
        ("week", MONDAY): "vacances",
        ("month", date(2026, 3, 1)): "mer",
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
    existing_connection.executescript(
        "INSERT INTO period_comment VALUES ('week', '2026-03-09', 'travail');"
    ).close()
    before = dump(existing_connection)
    report = import_history(
        existing_connection,
        make_history(
            make_measure("pas", [(FRIDAY, 12.5)]),
            period_comments=[
                {"period_type": "week", "start_day": MONDAY, "comment": "vacances"}
            ],
        ),
    )
    assert report["rejections"] == [
        {
            "moment": moment,
            "column": column,
            "content": content,
            "reason": f"Vidimost garde déjà un autre contenu : « {known} ».",
        }
        for moment, column, content, known in [
            ("13/03/2026", "sport / pas", "12,5", "100"),
            ("semaine du 09/03/2026", "semaines / commentaire", "vacances", "travail"),
        ]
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
        existing_connection, make_history(day_comments=[(FRIDAY, comments)])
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
    report = import_history(connection, make_history(day_comments=comments))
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


def test_comment_of_a_period_without_day_is_listed(
    connection: sqlite3.Connection,
) -> None:
    report = import_history(
        connection,
        make_history(
            make_measure("pas", [(FRIDAY, 1.0)]),
            period_comments=[
                {
                    "period_type": "month",
                    "start_day": date(2026, 4, 1),
                    "comment": "mer",
                }
            ],
        ),
    )
    assert report["comments"] == 0
    assert report["rejections"] == [
        {
            "moment": "04/2026",
            "column": "mois / commentaire",
            "content": "mer",
            "reason": "Aucune journée de cette période n'est enregistrée.",
        }
    ]
    assert list_period_comments(connection) == {}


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
        make_measure("pas", [(FRIDAY, 1.0)]),
        period_comments=[{"period_type": "week", "start_day": MONDAY, "comment": ""}],
    )
    with pytest.raises(sqlite3.IntegrityError):
        _ = import_history(connection, history)
    assert dump(connection) == before


def test_find_additions_leaves_its_arguments_alone() -> None:
    known = {1: "a"}
    assert find_additions(known, [(1, "a"), (2, "b")]) == ({2: "b"}, [])
    assert known == {1: "a"}
