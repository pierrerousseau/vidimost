"""Suite des valeurs d'une mesure dans le temps, à dessiner sur un graphique."""

from calendar import monthrange
from collections.abc import Iterator, Mapping
from datetime import date, timedelta
from typing import Literal, TypedDict

from vidimost.display import (
    NO_RESULT,
    RESULT_LABELS,
    SUMMARY_TYPE_LABELS,
    find_period_end,
    find_period_start,
    format_day,
    format_number,
    format_period,
    format_result,
    format_week_days,
    is_period_incomplete,
)
from vidimost.repository import (
    PeriodResults,
    PeriodType,
    SummaryChoice,
    SummaryType,
)
from vidimost.summary_table import list_chosen_types

type PointSpan = Literal["day"] | PeriodType
# Période affichée qui finit aujourd'hui.
type Shortcut = Literal["quarter", "year", "all"]

ONE_DAY = timedelta(days=1)
MONTHS_PER_QUARTER = 3
MONTHS_PER_YEAR = 12
# Noms affichés de la durée que couvre un point, dans l'ordre de la liste.
POINT_SPAN_LABELS: dict[PointSpan, str] = {
    "day": "jour",
    "week": "semaine",
    "month": "mois",
    "year": "année",
}
SHORTCUT_LABELS: dict[Shortcut, str] = {
    "quarter": "3 mois",
    "year": "1 an",
    "all": "Tout",
}


class Point(TypedDict):
    """Un jour ou une période, même sans valeur : la courbe s'y interrompt."""

    # Le jour, ou le premier de la période.
    day: date
    name: str
    value: float | None
    # La valeur, telle que la page l'affiche.
    text: str
    is_incomplete: bool


def subtract_months(day: date, months: int) -> date:
    """Garde le même jour, ou le dernier du mois s'il est plus court."""
    month_index = day.year * MONTHS_PER_YEAR + day.month - 1 - months
    year, month = month_index // MONTHS_PER_YEAR, month_index % MONTHS_PER_YEAR + 1
    return date(year, month, min(day.day, monthrange(year, month)[1]))


def find_shortcut_start(shortcut: Shortcut, first_day: date, today: date) -> date:
    if shortcut == "all":
        return first_day
    months = MONTHS_PER_QUARTER if shortcut == "quarter" else MONTHS_PER_YEAR
    return subtract_months(today, months)


def list_days_between(start: date, end: date) -> Iterator[date]:
    for index in range((end - start).days + 1):
        yield start + timedelta(days=index)


def list_period_starts(
    period_type: PeriodType, start: date, end: date
) -> Iterator[date]:
    """Commence à la période de `start`, même si elle est entamée ce jour-là."""
    start_day = find_period_start(period_type, start)
    while start_day <= end:
        yield start_day
        start_day = find_period_end(period_type, start_day) + ONE_DAY


def name_period(period_type: PeriodType, start_day: date) -> str:
    name = format_period(period_type, start_day)
    return f"{name}, {format_week_days(start_day)}" if period_type == "week" else name


def make_day_points(
    values: Mapping[date, float], start: date, end: date
) -> list[Point]:
    return [
        {
            "day": day,
            "name": format_day(day),
            "value": values.get(day),
            "text": format_number(values[day]) if day in values else NO_RESULT,
            "is_incomplete": False,
        }
        for day in list_days_between(start, end)
    ]


def label_available_types(choice: SummaryChoice) -> dict[SummaryType, str]:
    """Nomme les résumés qui existent pour une mesure, choisis ou non."""
    return {**SUMMARY_TYPE_LABELS} if choice["weight_id"] is None else RESULT_LABELS


def choose_summary_type(
    choice: SummaryChoice, asked_type: SummaryType | None
) -> SummaryType:
    if asked_type is not None and asked_type in label_available_types(choice):
        return asked_type
    chosen_types = list_chosen_types(choice)
    return chosen_types[0] if chosen_types else "mean"


def pick_period_values(
    results: Mapping[tuple[date, int], PeriodResults],
    measure_id: int,
    summary_type: SummaryType,
) -> dict[date, float]:
    """Garde un seul résumé d'une seule mesure, par début de période."""
    return {
        start_day: value
        for (start_day, id), result in results.items()
        if id == measure_id and (value := result[summary_type]) is not None
    }


def make_period_points(
    period_type: PeriodType,
    summary_type: SummaryType,
    decimals: int,
    values: Mapping[date, float],
    start: date,
    end: date,
    today: date,
) -> list[Point]:
    return [
        {
            "day": start_day,
            "name": name_period(period_type, start_day),
            "value": values.get(start_day),
            "text": format_result(summary_type, values.get(start_day), decimals),
            "is_incomplete": is_period_incomplete(period_type, start_day, today),
        }
        for start_day in list_period_starts(period_type, start, end)
    ]
