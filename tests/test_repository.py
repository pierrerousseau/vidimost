import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path
from typing import cast

import pytest

from vidimost.database import connect
from vidimost.repository import (
    DailyEntryUpdate,
    NameTakenError,
    NewMeasure,
    SummaryChoice,
    create_group,
    create_measure,
    list_groups,
    list_measures,
    list_summary_choices,
    list_tracked_measures,
    read_daily_entry,
    update_daily_entry,
    update_summary_choices,
)


def test_list_groups_follows_position(database_path: Path) -> None:
    with closing(connect(database_path)) as connection:
        _ = connection.execute(
            """
            INSERT INTO measure_group (id, name, position)
            VALUES (1, 'sport', 2), (2, 'météo', 1)
            """
        )
        assert list_groups(connection) == [
            {"id": 2, "name": "météo"},
            {"id": 1, "name": "sport"},
        ]


def make_measure(group_id: int, name: str) -> NewMeasure:
    return {
        "group_id": group_id,
        "name": name,
        "value_type": "number",
        "unit": "km",
        "decimals": 2,
    }


def test_create_group_places_it_last(database_path: Path) -> None:
    with closing(connect(database_path)) as connection:
        _ = connection.execute(
            "INSERT INTO measure_group (name, position) VALUES ('sport', 7)"
        )
        create_group(connection, "météo")
        create_group(connection, "Sport")
    with closing(connect(database_path)) as connection:
        names = [group["name"] for group in list_groups(connection)]
    assert names == ["sport", "météo", "Sport"]


def test_create_group_refuses_name_already_taken(database_path: Path) -> None:
    with closing(connect(database_path)) as connection:
        create_group(connection, "météo")
        with pytest.raises(NameTakenError):
            create_group(connection, "météo")
        assert len(list_groups(connection)) == 1


def test_list_measures_follows_position(database_path: Path) -> None:
    with closing(connect(database_path)) as connection:
        _ = connection.executescript(
            """
            INSERT INTO measure_group (id, name, position) VALUES (1, 'météo', 1);
            INSERT INTO measure
                (id, group_id, name, position, value_type, unit, decimals)
            VALUES
                (1, 1, 'ciel', 2, 'text', NULL, NULL),
                (2, 1, 'température', 1, 'number', '°C', 1);
            """
        )
        assert list_measures(connection) == [
            {
                "id": 2,
                "group_id": 1,
                "name": "température",
                "value_type": "number",
                "unit": "°C",
                "decimals": 1,
            },
            {
                "id": 1,
                "group_id": 1,
                "name": "ciel",
                "value_type": "text",
                "unit": None,
                "decimals": None,
            },
        ]


def test_create_measure_places_it_last_in_its_group(database_path: Path) -> None:
    with closing(connect(database_path)) as connection:
        create_group(connection, "sport")
        create_group(connection, "jeux")
        create_measure(connection, make_measure(1, "vélo"))
        create_measure(connection, make_measure(1, "marche"))
        create_measure(connection, make_measure(2, "marche"))
    with closing(connect(database_path)) as connection:
        rows = connection.execute(
            "SELECT group_id, name, position, is_tracked FROM measure ORDER BY id"
        )
        assert [tuple(row) for row in cast(list[sqlite3.Row], rows.fetchall())] == [
            (1, "vélo", 1, 1),
            (1, "marche", 2, 1),
            (2, "marche", 1, 1),
        ]
        assert list_measures(connection)[0] == {"id": 1, **make_measure(1, "vélo")}


def test_create_measure_refuses_name_taken_in_its_group(database_path: Path) -> None:
    with closing(connect(database_path)) as connection:
        create_group(connection, "sport")
        create_measure(connection, make_measure(1, "vélo"))
        with pytest.raises(NameTakenError):
            create_measure(connection, make_measure(1, "vélo"))
        assert len(list_measures(connection)) == 1


def test_create_measure_does_not_hide_other_errors(database_path: Path) -> None:
    with (
        closing(connect(database_path)) as connection,
        pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"),
    ):
        create_measure(connection, make_measure(1, "vélo"))


@pytest.fixture
def filled_connection(connection: sqlite3.Connection) -> sqlite3.Connection:
    _ = connection.executescript(
        """
        INSERT INTO measure_group (id, name, position) VALUES (1, 'météo', 1);
        INSERT INTO measure
            (id, group_id, name, position, is_tracked, value_type, decimals)
        VALUES
            (1, 1, 'température', 2, 1, 'number', 1),
            (2, 1, 'ciel', 1, 1, 'text', NULL),
            (3, 1, 'pluie', 3, 0, 'number', 1);
        INSERT INTO daily_entry (day, comment)
        VALUES ('2026-03-14', 'jour de marche'), ('2026-03-15', NULL);
        INSERT INTO daily_value (measure_id, value_type, day, number_value, text_value)
        VALUES
            (1, 'number', '2026-03-14', 0, NULL),
            (2, 'text', '2026-03-14', NULL, '12'),
            (1, 'number', '2026-03-15', 7.5, NULL);
        """
    )
    return connection


def test_list_tracked_measures_follows_position(
    filled_connection: sqlite3.Connection,
) -> None:
    names = [measure["name"] for measure in list_tracked_measures(filled_connection)]
    assert names == ["ciel", "température"]


def test_read_daily_entry_keeps_types_and_zero(
    filled_connection: sqlite3.Connection,
) -> None:
    assert read_daily_entry(filled_connection, date(2026, 3, 14)) == {
        "values": {1: 0.0, 2: "12"},
        "comment": "jour de marche",
    }


def test_read_daily_entry_without_comment_or_without_entry(
    filled_connection: sqlite3.Connection,
) -> None:
    assert read_daily_entry(filled_connection, date(2026, 3, 15)) == {
        "values": {1: 7.5},
        "comment": None,
    }
    assert read_daily_entry(filled_connection, date(2026, 3, 16)) == {
        "values": {},
        "comment": None,
    }


def count_entries(connection: sqlite3.Connection) -> int:
    rows = connection.execute("SELECT day FROM daily_entry").fetchall()
    return len(cast(list[sqlite3.Row], rows))


def test_update_daily_entry_creates_the_day(
    filled_connection: sqlite3.Connection,
) -> None:
    day = date(2026, 3, 16)
    update_daily_entry(
        filled_connection, day, {"values": {1: 0.0, 2: None}, "comment": "repos"}
    )
    assert read_daily_entry(filled_connection, day) == {
        "values": {1: 0.0},
        "comment": "repos",
    }


def test_update_daily_entry_corrects_and_erases(
    filled_connection: sqlite3.Connection,
) -> None:
    day, other_day = date(2026, 3, 14), date(2026, 3, 15)
    other_entry = read_daily_entry(filled_connection, other_day)
    update_daily_entry(
        filled_connection, day, {"values": {1: -2.5, 2: None}, "comment": None}
    )
    assert read_daily_entry(filled_connection, day) == {
        "values": {1: -2.5},
        "comment": None,
    }
    assert read_daily_entry(filled_connection, other_day) == other_entry


def test_update_daily_entry_removes_an_emptied_day(
    filled_connection: sqlite3.Connection,
) -> None:
    before = count_entries(filled_connection)
    empty: DailyEntryUpdate = {"values": {1: None, 2: None}, "comment": None}
    update_daily_entry(filled_connection, date(2026, 3, 14), empty)
    assert count_entries(filled_connection) == before - 1
    update_daily_entry(filled_connection, date(2026, 3, 16), empty)
    assert count_entries(filled_connection) == before - 1


def test_update_daily_entry_keeps_values_it_does_not_mention(
    filled_connection: sqlite3.Connection,
) -> None:
    day = date(2026, 3, 14)
    update_daily_entry(filled_connection, day, {"values": {1: None}, "comment": None})
    assert read_daily_entry(filled_connection, day) == {
        "values": {2: "12"},
        "comment": None,
    }


def test_update_daily_entry_saves_all_or_nothing(
    filled_connection: sqlite3.Connection,
) -> None:
    day = date(2026, 3, 14)
    before = read_daily_entry(filled_connection, day)
    # La mesure 2 attend un texte : la base refuse le nombre.
    with pytest.raises(sqlite3.IntegrityError):
        update_daily_entry(
            filled_connection, day, {"values": {1: 5.0, 2: 5.0}, "comment": "autre"}
        )
    assert read_daily_entry(filled_connection, day) == before


def test_list_summary_choices_covers_every_number_measure(
    filled_connection: sqlite3.Connection,
) -> None:
    _ = filled_connection.executescript(
        """
        INSERT INTO measure_summary (measure_id, summary_type)
        VALUES (1, 'mean'), (1, 'change'), (1, 'weighted_mean');
        UPDATE measure SET weight_id = 3 WHERE id = 1;
        """
    )
    assert list_summary_choices(filled_connection) == {
        1: {"summary_types": {"mean", "change"}, "weight_id": 3},
        3: {"summary_types": set(), "weight_id": None},
    }


def list_weighted_means(connection: sqlite3.Connection) -> list[int]:
    """Lit la base directement, car `list_summary_choices` déduit ce résumé du poids."""
    rows = cast(
        list[tuple[int]],
        connection.execute(
            """
            SELECT measure_id FROM measure_summary
            WHERE summary_type = 'weighted_mean' ORDER BY measure_id
            """
        ).fetchall(),
    )
    return [measure_id for (measure_id,) in rows]


def test_update_summary_choices_adds_then_removes(
    filled_connection: sqlite3.Connection,
) -> None:
    day = date(2026, 3, 14)
    entry = read_daily_entry(filled_connection, day)
    # Les deux mesures se servent de poids l'une à l'autre.
    choices: dict[int, SummaryChoice] = {
        1: {"summary_types": {"mean", "min"}, "weight_id": 3},
        3: {"summary_types": {"max", "change"}, "weight_id": 1},
    }
    update_summary_choices(filled_connection, choices)
    assert list_summary_choices(filled_connection) == choices
    assert list_weighted_means(filled_connection) == [1, 3]

    choices = {
        1: {"summary_types": {"min"}, "weight_id": None},
        3: {"summary_types": set(), "weight_id": None},
    }
    update_summary_choices(filled_connection, choices)
    assert list_summary_choices(filled_connection) == choices
    assert list_weighted_means(filled_connection) == []
    assert read_daily_entry(filled_connection, day) == entry


def test_update_summary_choices_keeps_those_it_does_not_mention(
    filled_connection: sqlite3.Connection,
) -> None:
    choice: SummaryChoice = {"summary_types": {"mean"}, "weight_id": 1}
    update_summary_choices(filled_connection, {3: choice})
    update_summary_choices(
        filled_connection, {1: {"summary_types": {"max"}, "weight_id": None}}
    )
    assert list_summary_choices(filled_connection)[3] == choice
    assert list_weighted_means(filled_connection) == [3]


def test_update_summary_choices_saves_all_or_nothing(
    filled_connection: sqlite3.Connection,
) -> None:
    update_summary_choices(
        filled_connection, {1: {"summary_types": {"mean"}, "weight_id": 3}}
    )
    before = list_summary_choices(filled_connection)
    # La mesure 2 est un texte : la base refuse de lui donner un résumé.
    with pytest.raises(sqlite3.IntegrityError):
        update_summary_choices(
            filled_connection,
            {
                1: {"summary_types": {"max"}, "weight_id": None},
                2: {"summary_types": {"mean"}, "weight_id": None},
            },
        )
    assert list_summary_choices(filled_connection) == before
    assert list_weighted_means(filled_connection) == [1]
