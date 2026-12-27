"""Mise en forme des valeurs affichées, en français."""

from datetime import date
from decimal import Decimal

# Noms écrits ici, car ceux de Python dépendent de la langue de la machine.
WEEKDAYS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
MONTHS = (
    *("janvier", "février", "mars", "avril", "mai", "juin", "juillet"),
    *("août", "septembre", "octobre", "novembre", "décembre"),
)


def format_number(value: float) -> str:
    """Passe par `Decimal`, car Python écrit « 1e-05 » pour un très petit nombre."""
    return f"{Decimal(repr(value)).normalize():f}".replace(".", ",")


def format_day(day: date) -> str:
    number = "1er" if day.day == 1 else day.day
    return f"{WEEKDAYS[day.weekday()]} {number} {MONTHS[day.month - 1]} {day.year}"
