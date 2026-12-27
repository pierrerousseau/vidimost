import sqlite3
from contextlib import closing
from pathlib import Path
from typing import cast

import pytest

from vidimost.database import connect
from vidimost.repository import (
    NameTakenError,
    NewMeasure,
    create_group,
    create_measure,
    list_groups,
    list_measures,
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
