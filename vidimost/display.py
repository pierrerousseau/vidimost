"""Mise en forme des valeurs affichées, en français."""

from collections.abc import Sequence
from datetime import date
from decimal import Decimal

from vidimost.repository import (
    Measure,
    MeasureGroup,
    SimpleSummaryType,
    ValueType,
)

# Noms écrits ici, car ceux de Python dépendent de la langue de la machine.
WEEKDAYS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
MONTHS = (
    *("janvier", "février", "mars", "avril", "mai", "juin", "juillet"),
    *("août", "septembre", "octobre", "novembre", "décembre"),
)

# Noms affichés des types de mesure.
VALUE_TYPE_LABELS: dict[ValueType, str] = {"number": "nombre", "text": "texte"}
# Noms affichés des résumés, dans l'ordre des colonnes.
SUMMARY_TYPE_LABELS: dict[SimpleSummaryType, str] = {
    "mean": "moyenne",
    "min": "minimum",
    "max": "maximum",
    "change": "progression",
}


def format_number(value: float) -> str:
    """Passe par `Decimal`, car Python écrit « 1e-05 » pour un très petit nombre."""
    return f"{Decimal(repr(value)).normalize():f}".replace(".", ",")


def format_value(value: float | str) -> str:
    return value if isinstance(value, str) else format_number(value)


def format_day(day: date) -> str:
    number = "1er" if day.day == 1 else day.day
    return f"{WEEKDAYS[day.weekday()]} {number} {MONTHS[day.month - 1]} {day.year}"


def label_measures(
    groups: Sequence[MeasureGroup], measures: Sequence[Measure]
) -> dict[int, str]:
    """Précise le groupe, car deux groupes peuvent avoir une mesure du même nom."""
    return {
        measure["id"]: f"{group['name']} – {measure['name']}"
        for group in groups
        for measure in measures
        if measure["group_id"] == group["id"]
    }
