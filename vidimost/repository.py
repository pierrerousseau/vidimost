"""Requêtes sur les données de Vidimost, réunies ici (ADR-0006)."""

import sqlite3
from datetime import date
from typing import Literal, TypedDict, cast

type ValueType = Literal["number", "text"]


class NameTakenError(Exception):
    """Le nom est déjà pris, là où il doit être unique."""


class MeasureGroup(TypedDict):
    id: int
    name: str


class NewMeasure(TypedDict):
    group_id: int
    name: str
    value_type: ValueType
    unit: str | None
    decimals: int | None


class Measure(NewMeasure):
    id: int


class DailyEntry(TypedDict):
    # Valeurs par identifiant de mesure. Une valeur absente n'y figure pas.
    values: dict[int, float | str]
    comment: str | None


class DailyEntryUpdate(TypedDict):
    # `None` efface la valeur. Une mesure qui n'y figure pas garde la sienne.
    values: dict[int, float | str | None]
    comment: str | None


class DailyValueRow(TypedDict):
    measure_id: int
    value: float | str


class CommentRow(TypedDict):
    comment: str | None


def read_rows(
    connection: sqlite3.Connection, query: str, parameters: tuple[str, ...] = ()
) -> object:
    """Rend des dictionnaires, dont l'appelant donne le type d'après sa requête."""
    cursor = connection.execute(query, parameters)
    rows = cast(list[sqlite3.Row], cursor.fetchall())
    return [dict(row) for row in rows]


def list_groups(connection: sqlite3.Connection) -> list[MeasureGroup]:
    query = "SELECT id, name FROM measure_group ORDER BY position, id"
    return cast(list[MeasureGroup], read_rows(connection, query))


def list_measures(connection: sqlite3.Connection) -> list[Measure]:
    query = """
        SELECT id, group_id, name, value_type, unit, decimals
        FROM measure ORDER BY position, id
    """
    return cast(list[Measure], read_rows(connection, query))


def list_tracked_measures(connection: sqlite3.Connection) -> list[Measure]:
    query = """
        SELECT id, group_id, name, value_type, unit, decimals
        FROM measure WHERE is_tracked = 1 ORDER BY position, id
    """
    return cast(list[Measure], read_rows(connection, query))


def read_daily_entry(connection: sqlite3.Connection, day: date) -> DailyEntry:
    """Rend une journée vide si rien n'est enregistré ce jour-là."""
    parameters = (day.isoformat(),)
    value_query = """
        SELECT measure_id, coalesce(number_value, text_value) AS value
        FROM daily_value WHERE day = ?
    """
    comment_query = "SELECT comment FROM daily_entry WHERE day = ?"
    values = cast(list[DailyValueRow], read_rows(connection, value_query, parameters))
    comments = cast(list[CommentRow], read_rows(connection, comment_query, parameters))
    return {
        "values": {row["measure_id"]: row["value"] for row in values},
        "comment": comments[0]["comment"] if comments else None,
    }


def update_daily_entry(
    connection: sqlite3.Connection, day: date, entry: DailyEntryUpdate
) -> None:
    """Crée la journée au besoin, et la supprime s'il n'en reste rien.

    Tout se fait dans une transaction, pour ne jamais garder une moitié de saisie.
    """
    day_text = day.isoformat()
    # La base refuse une valeur dont le type n'est pas celui de la mesure.
    new_values = [
        (measure_id, "text", day_text, None, value)
        if isinstance(value, str)
        else (measure_id, "number", day_text, value, None)
        for measure_id, value in entry["values"].items()
        if value is not None
    ]
    with connection:
        _ = connection.execute(
            """
            INSERT INTO daily_entry (day, comment) VALUES (?, ?)
            ON CONFLICT (day) DO UPDATE SET comment = excluded.comment
            """,
            (day_text, entry["comment"]),
        )
        _ = connection.executemany(
            "DELETE FROM daily_value WHERE day = ? AND measure_id = ?",
            [(day_text, measure_id) for measure_id in entry["values"]],
        )
        _ = connection.executemany(
            """
            INSERT INTO daily_value
                (measure_id, value_type, day, number_value, text_value)
            VALUES (?, ?, ?, ?, ?)
            """,
            new_values,
        )
        _ = connection.execute(
            """
            DELETE FROM daily_entry
            WHERE day = ? AND comment IS NULL
                AND NOT EXISTS (SELECT 1 FROM daily_value WHERE day = daily_entry.day)
            """,
            (day_text,),
        )


def create_group(connection: sqlite3.Connection, name: str) -> None:
    """Place le groupe en dernier.

    L'unicité du nom est laissée à la base : la vérifier avant d'écrire laisserait
    passer deux demandes simultanées, comme un double clic.
    """
    try:
        with connection:
            _ = connection.execute(
                """
                INSERT INTO measure_group (name, position)
                SELECT ?, coalesce(max(position), 0) + 1 FROM measure_group
                """,
                (name,),
            )
    except sqlite3.IntegrityError as error:
        if error.sqlite_errorname != "SQLITE_CONSTRAINT_UNIQUE":
            raise
        raise NameTakenError(name) from error


def create_measure(connection: sqlite3.Connection, measure: NewMeasure) -> None:
    """Place la mesure en dernier dans son groupe."""
    try:
        with connection:
            _ = connection.execute(
                """
                INSERT INTO measure
                    (group_id, name, value_type, unit, decimals, position)
                SELECT :group_id, :name, :value_type, :unit, :decimals,
                    coalesce(max(position), 0) + 1
                FROM measure WHERE group_id = :group_id
                """,
                measure,
            )
    except sqlite3.IntegrityError as error:
        if error.sqlite_errorname != "SQLITE_CONSTRAINT_UNIQUE":
            raise
        raise NameTakenError(measure["name"]) from error
