"""Requêtes sur les données de Vidimost, réunies ici (ADR-0006)."""

import json
import sqlite3
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from datetime import date
from decimal import Decimal
from typing import Literal, TypedDict, cast

type ValueType = Literal["number", "text"]
type PeriodType = Literal["week", "month", "year"]
# Résumés qui se choisissent sans autre réglage.
type SimpleSummaryType = Literal["mean", "min", "max", "change"]
type SummaryType = SimpleSummaryType | Literal["weighted_mean"]

# Modificateurs de date de SQLite qui mènent d'une journée au début de sa période :
# https://www.sqlite.org/lang_datefunc.html. Une semaine commence six jours avant son
# dimanche.
PERIOD_START_MODIFIERS: dict[PeriodType, tuple[str, str]] = {
    "week": ("weekday 0", "-6 days"),
    "month": ("start of month", "+0 days"),
    "year": ("start of year", "+0 days"),
}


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


class SummaryChoice(TypedDict):
    """Résumés choisis pour une mesure.

    La moyenne pondérée se déduit du poids : elle ne peut pas être choisie sans lui.
    """

    summary_types: set[SimpleSummaryType]
    weight_id: int | None


class PeriodResults(TypedDict):
    """Résumés d'une mesure sur une période, sans arrondi."""

    mean: float
    min: float
    max: float
    # `None` s'il n'y a pas de résultat.
    change: float | None
    weighted_mean: float | None


class DailyEntry(TypedDict):
    # Valeurs par identifiant de mesure. Une valeur absente n'y figure pas.
    values: dict[int, float | str]
    comment: str | None


class DailyEntryUpdate(TypedDict):
    # `None` efface la valeur. Une mesure qui n'y figure pas garde la sienne.
    values: dict[int, float | str | None]
    comment: str | None


class ImportedMeasure(TypedDict):
    """Mesure reprise du tableur, à créer si elle manque dans son groupe."""

    group_name: str
    name: str
    value_type: ValueType
    decimals: int | None
    # Dans l'ordre du tableur, qui peut répéter une date.
    values: Sequence[tuple[date, float | str]]


class PeriodComment(TypedDict):
    period_type: PeriodType
    start_day: date
    comment: str


class ImportRejection(TypedDict):
    """Contenu du tableur qui n'est pas repris."""

    # Date ou période, telle que le tableur l'affiche.
    moment: str
    column: str
    content: str
    reason: str


class WeightRow(TypedDict):
    id: int
    weight_id: int | None


class SummaryRow(TypedDict):
    measure_id: int
    summary_type: SimpleSummaryType


class StartDayRow(TypedDict):
    start_day: str


class PeriodResultsRow(PeriodResults, StartDayRow):
    measure_id: int


class DailyValueRow(TypedDict):
    measure_id: int
    value: float | str


class CommentRow(TypedDict):
    comment: str | None


class DayRow(TypedDict):
    day: str


class DayValueRow(DayRow):
    value: float | str


class YearValueRow(DayRow):
    # `None` pour une journée sans aucun nombre.
    measure_id: int | None
    value: float | None


class DayCommentRow(DayRow):
    comment: str


class PeriodCommentRow(TypedDict):
    period_type: PeriodType
    start_day: str
    comment: str


def read_rows(
    connection: sqlite3.Connection, query: str, parameters: tuple[str | int, ...] = ()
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


def list_summary_choices(connection: sqlite3.Connection) -> dict[int, SummaryChoice]:
    """Rend les choix de chaque mesure de type nombre, même si elle n'en a aucun."""
    weight_query = "SELECT id, weight_id FROM measure WHERE value_type = 'number'"
    summary_query = """
        SELECT measure_id, summary_type
        FROM measure_summary WHERE summary_type <> 'weighted_mean'
    """
    weights = cast(list[WeightRow], read_rows(connection, weight_query))
    summaries = cast(list[SummaryRow], read_rows(connection, summary_query))
    summary_types: defaultdict[int, set[SimpleSummaryType]] = defaultdict(set)
    for row in summaries:
        summary_types[row["measure_id"]].add(row["summary_type"])
    return {
        row["id"]: {
            "summary_types": summary_types[row["id"]],
            "weight_id": row["weight_id"],
        }
        for row in weights
    }


def list_periods(connection: sqlite3.Connection, period_type: PeriodType) -> list[date]:
    """Rend le début de chaque période qui a une journée, la plus récente d'abord."""
    query = """
        SELECT DISTINCT date(day, ?, ?) AS start_day
        FROM daily_entry ORDER BY start_day DESC
    """
    modifiers = PERIOD_START_MODIFIERS[period_type]
    rows = cast(list[StartDayRow], read_rows(connection, query, modifiers))
    return [date.fromisoformat(row["start_day"]) for row in rows]


def parse_decimals(json_values: str) -> list[Decimal | None]:
    """Lit les nombres tels que saisis, et non leur valeur binaire approchée."""
    return cast(
        list[Decimal | None],
        json.loads(json_values, parse_float=Decimal, parse_int=Decimal),
    )


def compute_decimal_mean(json_values: str, json_weights: str) -> float | None:
    """Reçoit des listes JSON, car SQLite ne passe pas de liste à une fonction."""
    pairs = [
        (value, weight)
        for value, weight in zip(
            parse_decimals(json_values), parse_decimals(json_weights), strict=True
        )
        if value is not None and weight is not None
    ]
    total_weight = sum(weight for _, weight in pairs)
    if not total_weight:
        return None
    return float(sum(value * weight for value, weight in pairs) / total_weight)


def subtract_decimals(value: float, previous: float | None) -> float | None:
    if previous is None:
        return None
    return float(Decimal(repr(value)) - Decimal(repr(previous)))


def register_decimal_functions(connection: sqlite3.Connection) -> None:
    """Remplace les calculs binaires de SQLite, faux quand des nombres se compensent.

    0,1 + 0,2 - 0,3 y donne 2,8e-17, et 68,04 - 75,89 donne -7,849999999999994.
    """
    connection.create_function(
        "decimal_mean", 2, compute_decimal_mean, deterministic=True
    )
    connection.create_function(
        "subtract_decimals", 2, subtract_decimals, deterministic=True
    )


def list_period_results(
    connection: sqlite3.Connection, period_type: PeriodType
) -> dict[tuple[date, int], PeriodResults]:
    """Rend les résultats par début de période et par mesure.

    Une mesure sans valeur dans une période n'y figure pas.
    """
    query = """
        WITH weighted_value AS (
            SELECT
                date(daily_value.day, ?, ?) AS start_day,
                daily_value.day,
                measure.id AS measure_id,
                daily_value.number_value AS value,
                weight.number_value AS weight
            FROM daily_value
            JOIN measure ON measure.id = daily_value.measure_id
            LEFT JOIN daily_value AS weight
                ON weight.measure_id = measure.weight_id
                AND weight.day = daily_value.day
            WHERE measure.value_type = 'number'
        ),
        result AS (
            SELECT
                start_day,
                measure_id,
                decimal_mean(
                    json_group_array(value), json_group_array(1)
                ) AS mean,
                min(value) AS min,
                max(value) AS max,
                -- Un jour sans poids donne NULL, que la moyenne ignore.
                decimal_mean(
                    json_group_array(value), json_group_array(weight)
                ) AS weighted_mean,
                max(day) AS last_day
            FROM weighted_value GROUP BY start_day, measure_id
        )
        SELECT
            result.*,
            -- La ligne précédente est celle de la dernière période qui a une valeur,
            -- même lointaine.
            subtract_decimals(
                latest.number_value,
                lag(latest.number_value) OVER (
                    PARTITION BY result.measure_id ORDER BY result.start_day
                )
            ) AS change
        FROM result
        JOIN daily_value AS latest
            ON latest.measure_id = result.measure_id AND latest.day = result.last_day
    """
    register_decimal_functions(connection)
    modifiers = PERIOD_START_MODIFIERS[period_type]
    rows = cast(list[PeriodResultsRow], read_rows(connection, query, modifiers))
    return {
        (date.fromisoformat(row["start_day"]), row["measure_id"]): {
            "mean": row["mean"],
            "min": row["min"],
            "max": row["max"],
            "change": row["change"],
            "weighted_mean": row["weighted_mean"],
        }
        for row in rows
    }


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


def list_days(connection: sqlite3.Connection) -> set[date]:
    rows = cast(list[DayRow], read_rows(connection, "SELECT day FROM daily_entry"))
    return {date.fromisoformat(row["day"]) for row in rows}


def list_measure_values(
    connection: sqlite3.Connection, measure_id: int
) -> dict[date, float | str]:
    query = """
        SELECT day, coalesce(number_value, text_value) AS value
        FROM daily_value WHERE measure_id = ?
    """
    rows = cast(list[DayValueRow], read_rows(connection, query, (measure_id,)))
    return {date.fromisoformat(row["day"]): row["value"] for row in rows}


def list_year_values(
    connection: sqlite3.Connection, year: int
) -> dict[date, dict[int, float]]:
    """Rend les nombres de chaque journée par mesure, la plus récente d'abord.

    Une journée enregistrée sans aucun nombre y figure, sans valeur.
    """
    query = """
        SELECT daily_entry.day, measure_id, number_value AS value
        FROM daily_entry
        LEFT JOIN daily_value
            ON daily_value.day = daily_entry.day AND value_type = 'number'
        WHERE daily_entry.day BETWEEN ? AND ?
        ORDER BY daily_entry.day DESC
    """
    bounds = (date(year, 1, 1).isoformat(), date(year, 12, 31).isoformat())
    rows = cast(list[YearValueRow], read_rows(connection, query, bounds))
    values: defaultdict[date, dict[int, float]] = defaultdict(dict)
    for row in rows:
        day_values = values[date.fromisoformat(row["day"])]
        if row["measure_id"] is not None and row["value"] is not None:
            day_values[row["measure_id"]] = row["value"]
    return dict(values)


def list_day_comments(connection: sqlite3.Connection) -> dict[date, str]:
    query = "SELECT day, comment FROM daily_entry WHERE comment IS NOT NULL"
    rows = cast(list[DayCommentRow], read_rows(connection, query))
    return {date.fromisoformat(row["day"]): row["comment"] for row in rows}


def list_period_comments(
    connection: sqlite3.Connection,
) -> dict[tuple[PeriodType, date], str]:
    query = "SELECT period_type, start_day, comment FROM period_comment"
    rows = cast(list[PeriodCommentRow], read_rows(connection, query))
    return {
        (row["period_type"], date.fromisoformat(row["start_day"])): row["comment"]
        for row in rows
    }


# Les fonctions `insert_*` ne valident rien : l'appelant ouvre la transaction, pour
# pouvoir y réunir plusieurs ajouts.


def insert_days(connection: sqlite3.Connection, days: Iterable[date]) -> None:
    _ = connection.executemany(
        "INSERT INTO daily_entry (day) VALUES (?)", [(day.isoformat(),) for day in days]
    )


def insert_day_comments(
    connection: sqlite3.Connection, comments: Mapping[date, str]
) -> None:
    """Suppose des journées déjà enregistrées, et sans commentaire."""
    _ = connection.executemany(
        "UPDATE daily_entry SET comment = ? WHERE day = ?",
        [(comment, day.isoformat()) for day, comment in comments.items()],
    )


def insert_period_comments(
    connection: sqlite3.Connection, comments: Mapping[tuple[PeriodType, date], str]
) -> None:
    _ = connection.executemany(
        "INSERT INTO period_comment (period_type, start_day, comment) VALUES (?, ?, ?)",
        [
            (period_type, start_day.isoformat(), comment)
            for (period_type, start_day), comment in comments.items()
        ],
    )


def insert_values(
    connection: sqlite3.Connection, values: Iterable[tuple[int, date, float | str]]
) -> None:
    # La base refuse une valeur dont le type n'est pas celui de la mesure.
    rows = [
        (measure_id, "text", day.isoformat(), None, value)
        if isinstance(value, str)
        else (measure_id, "number", day.isoformat(), value, None)
        for measure_id, day, value in values
    ]
    _ = connection.executemany(
        """
        INSERT INTO daily_value
            (measure_id, value_type, day, number_value, text_value)
        VALUES (?, ?, ?, ?, ?)
        """,
        rows,
    )


def insert_group(connection: sqlite3.Connection, name: str) -> None:
    """Place le groupe en dernier."""
    _ = connection.execute(
        """
        INSERT INTO measure_group (name, position)
        SELECT ?, coalesce(max(position), 0) + 1 FROM measure_group
        """,
        (name,),
    )


def insert_measure(connection: sqlite3.Connection, measure: NewMeasure) -> None:
    """Place la mesure en dernier dans son groupe."""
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


def update_daily_entry(
    connection: sqlite3.Connection, day: date, entry: DailyEntryUpdate
) -> None:
    """Crée la journée au besoin, et la supprime s'il n'en reste rien.

    Tout se fait dans une transaction, pour ne jamais garder une moitié de saisie.
    """
    day_text = day.isoformat()
    new_values = [
        (measure_id, day, value)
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
        insert_values(connection, new_values)
        _ = connection.execute(
            """
            DELETE FROM daily_entry
            WHERE day = ? AND comment IS NULL
                AND NOT EXISTS (SELECT 1 FROM daily_value WHERE day = daily_entry.day)
            """,
            (day_text,),
        )


def update_summary_choices(
    connection: sqlite3.Connection, choices: Mapping[int, SummaryChoice]
) -> None:
    """Remplace les choix des mesures données, sans toucher à ceux des autres.

    La base accepterait une moyenne pondérée sans poids : les deux s'écrivent donc
    toujours ensemble.
    """
    simple_summaries = [
        (measure_id, summary_type)
        for measure_id, choice in choices.items()
        for summary_type in choice["summary_types"]
    ]
    weighted_means = [
        (measure_id, "weighted_mean")
        for measure_id, choice in choices.items()
        if choice["weight_id"] is not None
    ]
    with connection:
        _ = connection.executemany(
            "DELETE FROM measure_summary WHERE measure_id = ?",
            [(measure_id,) for measure_id in choices],
        )
        _ = connection.executemany(
            "UPDATE measure SET weight_id = ? WHERE id = ?",
            [(choice["weight_id"], id) for id, choice in choices.items()],
        )
        _ = connection.executemany(
            "INSERT INTO measure_summary (measure_id, summary_type) VALUES (?, ?)",
            simple_summaries + weighted_means,
        )


def create_group(connection: sqlite3.Connection, name: str) -> None:
    """L'unicité du nom est laissée à la base.

    La vérifier avant d'écrire laisserait passer deux demandes simultanées, comme un
    double clic.
    """
    try:
        with connection:
            insert_group(connection, name)
    except sqlite3.IntegrityError as error:
        if error.sqlite_errorname != "SQLITE_CONSTRAINT_UNIQUE":
            raise
        raise NameTakenError(name) from error


def create_measure(connection: sqlite3.Connection, measure: NewMeasure) -> None:
    try:
        with connection:
            insert_measure(connection, measure)
    except sqlite3.IntegrityError as error:
        if error.sqlite_errorname != "SQLITE_CONSTRAINT_UNIQUE":
            raise
        raise NameTakenError(measure["name"]) from error
