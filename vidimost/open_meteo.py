"""Interprétation d'un fichier CSV quotidien d'Open-Meteo."""

import csv
from collections.abc import Collection, Iterable, Mapping, Sequence
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from io import StringIO
from itertools import groupby
from typing import IO, TypedDict

from vidimost.display import NO_RESULT, WEATHER_LABELS
from vidimost.errors import WeatherFileError
from vidimost.forms import check_number, parse_day, parse_number
from vidimost.repository import ImportRejection, WeatherColumn

# Titre de chaque colonne dans le fichier. Une autre unité donne un autre titre.
WEATHER_TITLES: dict[WeatherColumn, str] = {
    "weather_code": "weather_code (wmo code)",
    "sunshine_duration": "sunshine_duration (s)",
    "temperature_2m_mean": "temperature_2m_mean (°C)",
    "temperature_2m_max": "temperature_2m_max (°C)",
    "temperature_2m_min": "temperature_2m_min (°C)",
    "precipitation_sum": "precipitation_sum (mm)",
    "precipitation_hours": "precipitation_hours (h)",
}
# Première colonne du tableau, qui contient la date.
DAY_TITLE = "time"
DAY_INDEX = 0
# Titre présent dans la description du lieu, au début du fichier.
PLACE_TITLE = "latitude"
SECONDS_PER_HOUR = 3600
# Précision d'une durée de soleil, en heures.
SUNSHINE_STEP = Decimal("0.1")
# Codes de temps, de peu nuageux à couvert, que l'historique note sur deux chiffres.
# Les autres ne changent pas.
CLOUD_CODES = {1.0: 10.0, 2.0: 20.0, 3.0: 30.0}

# Ligne du fichier, avec son numéro à partir de 1.
type NumberedLine = tuple[int, list[str]]


class WeatherTable(TypedDict):
    titles: list[str]
    lines: list[NumberedLine]


class ColumnMatch(TypedDict):
    # Place, dans le fichier, de chaque colonne à reprendre qui s'y trouve.
    indexes: dict[WeatherColumn, int]
    # Colonnes à reprendre qui manquent dans le fichier.
    missing: list[WeatherColumn]
    # Titres du fichier qui ne sont pas à reprendre.
    unused: list[str]


class Weather(TypedDict):
    # Valeurs converties. Une colonne sans aucune valeur garde sa liste, vide.
    values: dict[WeatherColumn, list[tuple[date, float]]]
    rejections: list[ImportRejection]


def read_lines(file: IO[bytes]) -> list[NumberedLine]:
    try:
        # Un tableur peut ajouter une marque invisible au début du fichier.
        reader = csv.reader(StringIO(file.read().decode("utf-8-sig"), newline=""))
        return [(reader.line_num, line) for line in reader]
    except (UnicodeDecodeError, csv.Error) as error:
        raise WeatherFileError(
            "Le fichier n'est pas un fichier .csv lisible."
        ) from error


def is_filled(line: NumberedLine) -> bool:
    return any(cell.strip() for cell in line[1])


def split_blocks(lines: Iterable[NumberedLine]) -> list[list[NumberedLine]]:
    """Une ligne vide sépare la description du lieu de chaque tableau."""
    return [list(block) for filled, block in groupby(lines, is_filled) if filled]


def read_weather_table(file: IO[bytes]) -> WeatherTable:
    """Rend le tableau quotidien, après avoir vérifié que le fichier n'a que lui.

    Un tableau heure par heure ou un second lieu donnerait plusieurs valeurs pour une
    même journée, et rien ne dirait laquelle prendre.
    """
    blocks = split_blocks(read_lines(file))
    if not blocks or PLACE_TITLE not in blocks[0][0][1]:
        raise WeatherFileError("Le fichier ne vient pas d'Open-Meteo.")
    place, *tables = blocks
    # Une ligne de titres, puis une par lieu.
    if len(place) > 2:
        raise WeatherFileError("Le fichier contient plusieurs lieux.")
    if len(tables) != 1 or tables[0][0][1][DAY_INDEX] != DAY_TITLE:
        raise WeatherFileError("Le fichier doit contenir un seul tableau, par jour.")
    (_, titles), *lines = tables[0]
    if all(parse_day(line[DAY_INDEX]) is None for _, line in lines):
        raise WeatherFileError("Le tableau du fichier ne contient aucune journée.")
    return {"titles": titles, "lines": lines}


def match_columns(
    titles: Sequence[str], wanted: Collection[WeatherColumn]
) -> ColumnMatch:
    """Refuse une autre unité : les valeurs seraient fausses sans que rien le montre."""
    # Le nom s'arrête à l'espace qui précède l'unité.
    names = [title.partition(" ")[0] for title in titles]
    for name in wanted:
        if names.count(name) > 1:
            raise WeatherFileError(f"Le fichier a plusieurs colonnes « {name} ».")
        if name in names and (title := titles[names.index(name)]) != (
            expected := WEATHER_TITLES[name]
        ):
            raise WeatherFileError(
                f"Le fichier a une colonne « {title} », au lieu de « {expected} »."
            )
    return {
        "indexes": {name: names.index(name) for name in wanted if name in names},
        "missing": [name for name in wanted if name not in names],
        "unused": [
            title
            for index, title in enumerate(titles)
            if index != DAY_INDEX and names[index] not in wanted
        ],
    }


def convert_sunshine(seconds: str) -> float:
    """Arrondit la moitié vers le haut : `round` rendrait 1,2 pour 1,25 h."""
    hours = Decimal(seconds.replace(",", ".")) / SECONDS_PER_HOUR
    return float(hours.quantize(SUNSHINE_STEP, ROUND_HALF_UP))


def convert_value(name: WeatherColumn, text: str) -> float:
    """Suppose un nombre accepté par `check_number`."""
    if name == "sunshine_duration":
        return convert_sunshine(text)
    number = parse_number(text)
    return CLOUD_CODES.get(number, number) if name == "weather_code" else number


def reject_line(line: NumberedLine, reason: str) -> ImportRejection:
    """Écarte une ligne en une seule fois, et non valeur par valeur."""
    number, cells = line
    return {
        "moment": cells[DAY_INDEX].strip() or f"ligne {number}",
        "column": "toutes",
        "content": NO_RESULT,
        "reason": reason,
    }


def read_day(line: NumberedLine, width: int, today: date) -> date | ImportRejection:
    """Rend la date de la ligne, ou ce qu'il faut signaler si elle est écartée."""
    cells = line[1]
    day = parse_day(cells[DAY_INDEX].strip())
    if day is None:
        return reject_line(line, "La date de la ligne est absente ou illisible.")
    if day >= today:
        return reject_line(
            line, "La journée n'est pas finie : ses valeurs sont des prévisions."
        )
    # Une case en plus ou en moins décale les suivantes vers une autre colonne.
    if len(cells) != width:
        return reject_line(line, "La ligne n'a pas une case par colonne.")
    return day


def parse_weather(
    table: WeatherTable, indexes: Mapping[WeatherColumn, int], today: date
) -> Weather:
    """Lit seulement les colonnes données, avec leur place dans le tableau."""
    values: dict[WeatherColumn, list[tuple[date, float]]] = {
        name: [] for name in indexes
    }
    rejections: list[ImportRejection] = []
    for line in table["lines"]:
        day = read_day(line, len(table["titles"]), today)
        if not isinstance(day, date):
            rejections.append(day)
            continue
        for name, index in indexes.items():
            text = line[1][index].strip()
            if not text:
                continue
            reason = check_number(WEATHER_LABELS[name], text)
            if reason is None:
                values[name].append((day, convert_value(name, text)))
            else:
                rejections.append(
                    {
                        "moment": day.isoformat(),
                        "column": WEATHER_LABELS[name],
                        "content": text,
                        "reason": reason,
                    }
                )
    return {"values": values, "rejections": rejections}
