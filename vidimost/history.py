"""Interprétation du tableur dont l'historique est repris."""

import re
from collections.abc import Callable, Iterable, Mapping
from datetime import date, timedelta
from functools import partial
from typing import TypedDict

from vidimost.display import format_number
from vidimost.errors import SpreadsheetError
from vidimost.forms import (
    DECIMALS_MAX,
    check_name,
    check_number,
    parse_comments,
    parse_number,
)
from vidimost.repository import (
    ImportedMeasure,
    ImportRejection,
    PeriodComment,
    PeriodType,
    ValueType,
)
from vidimost.spreadsheet import Cell, Row, Sheet

DAY_SHEET = "jours"
# Onglets dont seuls les commentaires sont repris.
PERIOD_SHEETS: dict[str, PeriodType] = {"semaines": "week", "mois": "month"}
# Période telle que le tableur l'écrit : l'année, puis le numéro de semaine ou de mois.
PERIOD = re.compile(r"([0-9]{4})//([0-9]{2})")
# Lignes d'en-tête, puis première ligne de données.
GROUP_LINE = 1
NAME_LINE = 2
FIRST_DATA_LINE = 3
# Colonne de la date ou de la période.
MOMENT_COLUMN = 0
COMMENT_NAME = "commentaire"
# Contenus d'une case qui n'a pas de valeur.
NO_VALUE_TEXTS = {"", "-"}
ALPHABET_SIZE = 26


class Column(TypedDict):
    # Pour les commentaires, le nom de l'onglet.
    group: str | None
    name: str
    # Inconnu tant que la colonne n'a aucune valeur.
    value_type: ValueType | None


class DayHistory(TypedDict):
    measures: list[ImportedMeasure]
    # Aucune liste n'est vide.
    comments: list[tuple[date, list[str]]]
    rejections: list[ImportRejection]


class PeriodHistory(TypedDict):
    comments: list[PeriodComment]
    rejections: list[ImportRejection]


class History(TypedDict):
    measures: list[ImportedMeasure]
    day_comments: list[tuple[date, list[str]]]
    period_comments: list[PeriodComment]
    rejections: list[ImportRejection]


def is_blank(cell: Cell) -> bool:
    return cell["number"] is None and cell["text"].strip() in NO_VALUE_TEXTS


def read_header(sheet: Sheet, line: int) -> dict[int, str]:
    cells = sheet.get(line, {}).items()
    return {column: text for column, cell in cells if (text := cell["text"].strip())}


def list_data_rows(sheet: Sheet) -> dict[int, Row]:
    return {line: row for line, row in sheet.items() if line >= FIRST_DATA_LINE}


def find_comment_column(sheet: Sheet, sheet_name: str) -> int:
    """Le nom peut être écrit à la place du groupe, s'il n'a pas de mesure dessous."""
    names = read_header(sheet, GROUP_LINE) | read_header(sheet, NAME_LINE)
    for column, name in names.items():
        if name == COMMENT_NAME:
            return column
    raise SpreadsheetError(
        f"La colonne « {COMMENT_NAME} » manque dans l'onglet « {sheet_name} »."
    )


def find_group(groups: Mapping[int, str], column: int) -> str | None:
    """Un groupe n'est écrit qu'au-dessus de sa première mesure."""
    starts = [start for start in groups if start <= column]
    return groups[max(starts)] if starts else None


def deduce_type(cells: Iterable[Cell]) -> ValueType | None:
    values = [cell for cell in cells if not is_blank(cell) and not cell["is_error"]]
    if not values:
        return None
    return "text" if all(cell["number"] is None for cell in values) else "number"


def check_columns(columns: Iterable[Column]) -> None:
    """Refuse un en-tête ambigu : des valeurs iraient sinon à la mauvaise mesure."""
    seen: set[tuple[str, str]] = set()
    for column in columns:
        group, name = column["group"], column["name"]
        if group is None:
            raise SpreadsheetError(f"La mesure « {name} » n'a pas de groupe.")
        error = check_name(f"Le nom du groupe « {group} »", group) or check_name(
            f"Le nom de la mesure « {name} »", name
        )
        if error:
            raise SpreadsheetError(error)
        if (group, name) in seen:
            raise SpreadsheetError(
                f"Deux colonnes du groupe « {group} » ont le même nom : « {name} »."
            )
        seen.add((group, name))


def read_measure_columns(sheet: Sheet, comment_column: int) -> dict[int, Column]:
    groups = read_header(sheet, GROUP_LINE)
    rows = list_data_rows(sheet).values()
    columns: dict[int, Column] = {
        column: {
            "group": find_group(groups, column),
            "name": name,
            "value_type": deduce_type(row[column] for row in rows if column in row),
        }
        for column, name in sorted(read_header(sheet, NAME_LINE).items())
        if column not in {MOMENT_COLUMN, comment_column}
    }
    check_columns(columns.values())
    return columns


def format_column(index: int, column: Column | None) -> str:
    """Désigne une colonne sans nom comme le fait le tableur : A, B… Z, AA."""
    if column is not None:
        return " / ".join(filter(None, (column["group"], column["name"])))
    letters, rest = "", index + 1
    while rest:
        rest, letter = divmod(rest - 1, ALPHABET_SIZE)
        letters = chr(ord("A") + letter) + letters
    return f"colonne {letters}"


def read_day(row: Row, today: date) -> date | str:
    """Rend la date de la ligne, ou la raison d'écarter ce qu'elle contient."""
    cell = row.get(MOMENT_COLUMN)
    if cell is None or is_blank(cell):
        return "La ligne n'a pas de date."
    if cell["day"] is None:
        return "La date de la ligne est illisible."
    if cell["day"] > today:
        return "Cette journée n'a pas encore commencé."
    return cell["day"]


def find_period_start(period_type: PeriodType, year: int, number: int) -> date | None:
    """Rend `None` si la période n'existe pas.

    Le tableur compte les semaines à partir du premier lundi de l'année, et non
    selon la norme ISO.
    """
    try:
        if period_type == "month":
            return date(year, number, 1)
        first_day = date(year, 1, 1)
        first_monday = first_day + timedelta(days=-first_day.weekday() % 7)
        monday = first_monday + timedelta(weeks=number - 1)
    except (ValueError, OverflowError):
        return None
    return monday if monday.year == year else None


def read_period(row: Row, period_type: PeriodType) -> date | str:
    """Rend le premier jour de la période, ou la raison d'écarter la ligne."""
    cell = row.get(MOMENT_COLUMN)
    if cell is None or is_blank(cell):
        return "La ligne n'a pas de période."
    match = PERIOD.fullmatch(cell["text"].strip())
    if match is None:
        return "La période de la ligne est illisible."
    start = find_period_start(period_type, int(match[1]), int(match[2]))
    return "Cette période n'existe pas." if start is None else start


def write_content(cell: Cell) -> str:
    """Écrit un nombre exact comme il se taperait dans la page « Journée »."""
    if cell["number"] is None:
        return cell["text"].strip()
    return f"{cell['number'].normalize():f}"


def check_cell(cell: Cell, column: Column | None) -> str | None:
    """Rend la raison d'écarter la case."""
    if cell["is_error"]:
        return "La case contient une erreur de calcul du tableur."
    if column is None:
        return "La colonne n'a pas de nom."
    if column["value_type"] == "number":
        return check_number(column["name"], write_content(cell))
    return None


def format_moment(line: int, row: Row) -> str:
    cell = row.get(MOMENT_COLUMN)
    return f"ligne {line}" if cell is None or is_blank(cell) else cell["text"]


def sort_cells(
    rows: Mapping[int, Row],
    columns: Mapping[int, Column],
    read_moment: Callable[[Row], date | str],
) -> tuple[dict[int, list[tuple[date, str]]], list[ImportRejection]]:
    """Sépare les contenus à reprendre, rangés par colonne, de ceux à écarter."""
    contents: dict[int, list[tuple[date, str]]] = {index: [] for index in columns}
    rejections: list[ImportRejection] = []
    for line, row in rows.items():
        moment = read_moment(row)
        for index, cell in sorted(row.items()):
            if index == MOMENT_COLUMN or is_blank(cell):
                continue
            column = columns.get(index)
            reason = check_cell(cell, column)
            if isinstance(moment, str):
                reason = moment
            elif reason is None:
                contents[index].append((moment, write_content(cell)))
            if reason is not None:
                rejections.append(
                    {
                        "moment": format_moment(line, row),
                        "column": format_column(index, column),
                        "content": cell["text"],
                        "reason": reason,
                    }
                )
    return contents, rejections


def count_decimals(numbers: Iterable[float]) -> int:
    counts = (len(format_number(number).partition(",")[2]) for number in numbers)
    return min(max(counts, default=0), DECIMALS_MAX)


def build_measure(
    column: Column, contents: Iterable[tuple[date, str]]
) -> ImportedMeasure | None:
    """Rend `None` pour une colonne sans valeur, dont le type est inconnu."""
    group, name = column["group"], column["name"]
    if group is None or column["value_type"] is None:
        return None
    if column["value_type"] == "text":
        return {
            "group_name": group,
            "name": name,
            "value_type": "text",
            "decimals": None,
            "values": list(contents),
        }
    numbers = [(day, parse_number(content)) for day, content in contents]
    return {
        "group_name": group,
        "name": name,
        "value_type": "number",
        "decimals": count_decimals(number for _, number in numbers),
        "values": numbers,
    }


def make_comment_column(sheet_name: str) -> Column:
    return {"group": sheet_name, "name": COMMENT_NAME, "value_type": "text"}


def split_comment(text: str) -> list[str]:
    """Le tableur sépare par des virgules les commentaires d'une même journée."""
    return parse_comments(text.replace(",", "\n"))


def parse_days(sheet: Sheet, today: date) -> DayHistory:
    comment_column = find_comment_column(sheet, DAY_SHEET)
    measure_columns = read_measure_columns(sheet, comment_column)
    contents, rejections = sort_cells(
        list_data_rows(sheet),
        measure_columns | {comment_column: make_comment_column(DAY_SHEET)},
        partial(read_day, today=today),
    )
    measures = (
        build_measure(column, contents[index])
        for index, column in measure_columns.items()
    )
    return {
        "measures": [measure for measure in measures if measure is not None],
        "comments": [
            (day, comments)
            for day, text in contents[comment_column]
            if (comments := split_comment(text))
        ],
        "rejections": rejections,
    }


def parse_periods(sheet: Sheet, sheet_name: str) -> PeriodHistory:
    period_type = PERIOD_SHEETS[sheet_name]
    comment_column = find_comment_column(sheet, sheet_name)
    # Les autres colonnes sont des résumés, que Vidimost recalcule.
    kept_columns = {MOMENT_COLUMN, comment_column}
    rows = {
        line: {index: cell for index, cell in row.items() if index in kept_columns}
        for line, row in list_data_rows(sheet).items()
    }
    contents, rejections = sort_cells(
        rows,
        {comment_column: make_comment_column(sheet_name)},
        partial(read_period, period_type=period_type),
    )
    return {
        "comments": [
            {"period_type": period_type, "start_day": start_day, "comment": comment}
            for start_day, comment in contents[comment_column]
        ],
        "rejections": rejections,
    }


def parse_history(sheets: Mapping[str, Sheet], today: date) -> History:
    days = parse_days(sheets[DAY_SHEET], today)
    periods = [parse_periods(sheets[name], name) for name in PERIOD_SHEETS]
    return {
        "measures": days["measures"],
        "day_comments": days["comments"],
        "period_comments": [
            comment for period in periods for comment in period["comments"]
        ],
        "rejections": days["rejections"]
        + [rejection for period in periods for rejection in period["rejections"]],
    }
