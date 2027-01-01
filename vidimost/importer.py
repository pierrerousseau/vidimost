"""Enregistrement de ce qui est repris d'un tableur ou d'un fichier Open-Meteo."""

import sqlite3
from collections.abc import Iterable, Mapping, Sequence
from datetime import date
from typing import TypedDict

from vidimost.display import VALUE_TYPE_LABELS, WEATHER_LABELS, format_value
from vidimost.errors import SpreadsheetError, WeatherFileError
from vidimost.history import COMMENT_NAME, DAY_SHEET, History
from vidimost.open_meteo import Weather
from vidimost.repository import (
    ImportedMeasure,
    ImportRejection,
    Measure,
    WeatherColumn,
    insert_day_comments,
    insert_days,
    insert_group,
    insert_measure,
    insert_values,
    list_day_comments,
    list_days,
    list_groups,
    list_measure_values,
    list_measures,
    replace_weather_measures,
)

# Groupe et nom, qui désignent ensemble une mesure dans le tableur.
type MeasureKey = tuple[str, str]


class ImportReport(TypedDict):
    """Ce que l'import a ajouté, puis ce qu'il n'a pas repris."""

    groups: int
    measures: int
    days: int
    values: int
    comments: int
    rejections: list[ImportRejection]


class WeatherReport(TypedDict):
    """Ce que l'import de la météo a ajouté, puis ce qu'il n'a pas repris."""

    days: int
    values: int
    rejections: list[ImportRejection]


class Conflict[Key, Value](TypedDict):
    key: Key
    known: Value
    imported: Value


def find_additions[Key, Value](
    known: Mapping[Key, Value], imported: Iterable[tuple[Key, Value]]
) -> tuple[dict[Key, Value], list[Conflict[Key, Value]]]:
    """Sépare ce qui manque de ce qui contredit une valeur déjà connue.

    Un contenu identique n'est ni l'un ni l'autre : le même fichier peut ainsi être
    importé plusieurs fois.
    """
    additions: dict[Key, Value] = {}
    conflicts: list[Conflict[Key, Value]] = []
    for key, value in imported:
        # Le tableur peut aussi répéter une date : la première ligne l'emporte.
        kept = known[key] if key in known else additions.setdefault(key, value)
        if kept != value:
            conflicts.append({"key": key, "known": kept, "imported": value})
    return additions, conflicts


def format_date(day: date) -> str:
    return f"{day:%d/%m/%Y}"


def reject_conflict(
    moment: str, column: str, known: float | str, imported: float | str
) -> ImportRejection:
    return {
        "moment": moment,
        "column": column,
        "content": format_value(imported),
        "reason": f"Vidimost garde déjà un autre contenu : « {format_value(known)} ».",
    }


def list_measures_by_key(connection: sqlite3.Connection) -> dict[MeasureKey, Measure]:
    group_names = {group["id"]: group["name"] for group in list_groups(connection)}
    return {
        (group_names[measure["group_id"]], measure["name"]): measure
        for measure in list_measures(connection)
    }


def check_types(
    measures: Sequence[ImportedMeasure], known: Mapping[MeasureKey, Measure]
) -> None:
    for measure in measures:
        key = (measure["group_name"], measure["name"])
        if key in known and known[key]["value_type"] != measure["value_type"]:
            raise SpreadsheetError(
                f"La mesure « {' / '.join(key)} » est de type "
                + f"{VALUE_TYPE_LABELS[known[key]['value_type']]} dans Vidimost, "
                + f"et de type {VALUE_TYPE_LABELS[measure['value_type']]} "
                + "dans le tableur."
            )


def add_measures(
    connection: sqlite3.Connection, measures: Sequence[ImportedMeasure]
) -> tuple[int, int]:
    """Rend le nombre de groupes et de mesures ajoutés."""
    known_groups = {group["name"] for group in list_groups(connection)}
    known_measures = list_measures_by_key(connection)
    check_types(measures, known_measures)
    # Un dictionnaire garde l'ordre du tableur, et chaque nom une seule fois.
    new_groups = dict.fromkeys(
        measure["group_name"]
        for measure in measures
        if measure["group_name"] not in known_groups
    )
    for name in new_groups:
        insert_group(connection, name)
    group_ids = {group["name"]: group["id"] for group in list_groups(connection)}
    new_measures = [
        measure
        for measure in measures
        if (measure["group_name"], measure["name"]) not in known_measures
    ]
    for measure in new_measures:
        insert_measure(
            connection,
            {
                "group_id": group_ids[measure["group_name"]],
                "name": measure["name"],
                "value_type": measure["value_type"],
                "unit": None,
                "decimals": measure["decimals"],
            },
        )
    return len(new_groups), len(new_measures)


def find_new_values(
    connection: sqlite3.Connection, measures: Iterable[ImportedMeasure]
) -> tuple[list[tuple[int, date, float | str]], list[ImportRejection]]:
    known_measures = list_measures_by_key(connection)
    new_values: list[tuple[int, date, float | str]] = []
    rejections: list[ImportRejection] = []
    for measure in measures:
        key = (measure["group_name"], measure["name"])
        measure_id = known_measures[key]["id"]
        additions, conflicts = find_additions(
            list_measure_values(connection, measure_id), measure["values"]
        )
        new_values += [(measure_id, day, value) for day, value in additions.items()]
        rejections += [
            reject_conflict(
                format_date(conflict["key"]),
                " / ".join(key),
                conflict["known"],
                conflict["imported"],
            )
            for conflict in conflicts
        ]
    return new_values, rejections


def find_new_day_comments(
    connection: sqlite3.Connection, comments: Iterable[tuple[date, list[str]]]
) -> tuple[dict[date, list[str]], list[ImportRejection]]:
    """N'ajoute rien à une journée déjà commentée : ses listes ont pu être corrigées."""
    known = {
        day: [*day_comments["positive"], *day_comments["negative"]]
        for day, day_comments in list_day_comments(connection).items()
    }
    additions, conflicts = find_additions(known, comments)
    return additions, [
        {
            "moment": format_date(conflict["key"]),
            "column": f"{DAY_SHEET} / {COMMENT_NAME}",
            "content": comment,
            "reason": "Vidimost garde déjà d'autres commentaires pour cette journée.",
        }
        for conflict in conflicts
        for comment in conflict["imported"]
        if comment not in conflict["known"]
    ]


def import_history(connection: sqlite3.Connection, history: History) -> ImportReport:
    """Ajoute ce qui manque, en entier ou pas du tout, sans rien remplacer."""
    with connection:
        # Réserve l'écriture dès maintenant : une saisie enregistrée entre la
        # comparaison et l'ajout ferait échouer l'import.
        _ = connection.execute("BEGIN IMMEDIATE")
        group_count, measure_count = add_measures(connection, history["measures"])
        values, value_rejections = find_new_values(connection, history["measures"])
        day_comments, day_rejections = find_new_day_comments(
            connection, history["comments"]
        )
        days = {day for _, day, _ in values} | day_comments.keys()
        new_days = sorted(days - list_days(connection))
        insert_days(connection, new_days)
        insert_values(connection, values)
        # Le tableur ne dit pas si un commentaire est positif ou négatif.
        insert_day_comments(
            connection,
            {
                day: {"positive": comments, "negative": []}
                for day, comments in day_comments.items()
            },
        )
    return {
        "groups": group_count,
        "measures": measure_count,
        "days": len(new_days),
        "values": len(values),
        "comments": sum(map(len, day_comments.values())),
        "rejections": history["rejections"] + value_rejections + day_rejections,
    }


def check_weather_measures(
    connection: sqlite3.Connection, measure_ids: Iterable[int]
) -> None:
    """Un choix vers une mesure supprimée se perdrait sinon sans rien dire."""
    number_ids = {
        measure["id"]
        for measure in list_measures(connection)
        if measure["value_type"] == "number"
    }
    if not number_ids.issuperset(measure_ids):
        raise WeatherFileError(
            "Une mesure choisie n'existe plus, ou n'est pas de type nombre."
        )


def find_new_weather(
    connection: sqlite3.Connection,
    weather: Weather,
    measure_ids: Mapping[WeatherColumn, int],
) -> tuple[list[tuple[int, date, float | str]], list[ImportRejection]]:
    new_values: list[tuple[int, date, float | str]] = []
    rejections: list[ImportRejection] = []
    for name, values in weather["values"].items():
        measure_id = measure_ids[name]
        known = list_measure_values(connection, measure_id)
        additions, conflicts = find_additions(known, values)
        new_values += [(measure_id, day, value) for day, value in additions.items()]
        rejections += [
            reject_conflict(
                # La date comme dans le fichier, et la valeur après conversion.
                conflict["key"].isoformat(),
                WEATHER_LABELS[name],
                conflict["known"],
                conflict["imported"],
            )
            for conflict in conflicts
        ]
    return new_values, rejections


def import_weather(
    connection: sqlite3.Connection,
    weather: Weather,
    measure_ids: Mapping[WeatherColumn, int],
) -> WeatherReport:
    """Retient les choix et ajoute les valeurs qui manquent, ou ne change rien."""
    with connection:
        # Même raison que dans `import_history`.
        _ = connection.execute("BEGIN IMMEDIATE")
        check_weather_measures(connection, measure_ids.values())
        replace_weather_measures(connection, measure_ids)
        values, rejections = find_new_weather(connection, weather, measure_ids)
        new_days = sorted({day for _, day, _ in values} - list_days(connection))
        insert_days(connection, new_days)
        insert_values(connection, values)
    return {
        "days": len(new_days),
        "values": len(values),
        "rejections": weather["rejections"] + rejections,
    }
