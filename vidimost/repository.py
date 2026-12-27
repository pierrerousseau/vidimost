"""Requêtes sur les données de Vidimost, réunies ici (ADR-0006)."""

import sqlite3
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


def read_rows(connection: sqlite3.Connection, query: str) -> object:
    """Rend des dictionnaires, dont l'appelant donne le type d'après sa requête."""
    rows = cast(list[sqlite3.Row], connection.execute(query).fetchall())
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
