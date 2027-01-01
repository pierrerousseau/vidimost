"""Mise en forme des valeurs affichées, en français."""

from calendar import monthrange
from collections.abc import Collection, Sequence
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from vidimost.repository import (
    Color,
    CommentCategory,
    Measure,
    MeasureGroup,
    PeriodType,
    SimpleSummaryType,
    SummaryType,
    ValueType,
    WeatherColumn,
)

# Place d'une couleur dans les valeurs d'une mesure, nommée comme dans `ColorChoice`.
type ColorPosition = Literal["low_color", "middle_color", "high_color"]
# La même place, pour un nombre fixé, nommée comme dans `Thresholds`.
type ThresholdPosition = Literal["low_threshold", "middle_threshold", "high_threshold"]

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
# Titres des colonnes du tableau des résumés.
RESULT_LABELS: dict[SummaryType, str] = {
    **SUMMARY_TYPE_LABELS,
    "weighted_mean": "moyenne pondérée",
}
# Noms affichés des sortes de période.
PERIOD_TYPE_LABELS: dict[PeriodType, str] = {
    "week": "Semaines",
    "month": "Mois",
    "year": "Années",
}
# Noms affichés des listes de commentaires, dans l'ordre des champs.
COMMENT_CATEGORY_LABELS: dict[CommentCategory, str] = {
    "positive": "Positif",
    "negative": "Négatif",
}
# Noms affichés des couleurs. Le blanc n'y est pas, car c'est l'absence de couleur.
COLOR_LABELS: dict[Color, str] = {
    "red": "rouge",
    "orange": "orange",
    "yellow": "jaune",
    "green": "vert",
    "blue": "bleu",
    "gray": "gris",
}
# Titres des colonnes de la page « Choix des couleurs ».
COLOR_POSITION_LABELS: dict[ColorPosition, str] = {
    "low_color": "valeurs basses",
    "middle_color": "milieu",
    "high_color": "valeurs hautes",
}
# Champ du nombre qui suit chaque liste de couleurs, dans la même colonne.
COLOR_THRESHOLDS: dict[ColorPosition, ThresholdPosition] = {
    "low_color": "low_threshold",
    "middle_color": "middle_threshold",
    "high_color": "high_threshold",
}
# Noms affichés des colonnes d'un fichier Open-Meteo, dans l'ordre du formulaire.
WEATHER_LABELS: dict[WeatherColumn, str] = {
    "weather_code": "code de temps",
    "sunshine_duration": "durée de soleil",
    "temperature_2m_mean": "température moyenne",
    "temperature_2m_max": "température maximale",
    "temperature_2m_min": "température minimale",
    "precipitation_sum": "précipitations",
    "precipitation_hours": "durée de précipitations",
}
# Affiché quand un résumé n'a pas de résultat, pour le distinguer de zéro.
NO_RESULT = "–"
# Chiffres fiables d'un résultat. Les suivants viennent de son écriture en binaire :
# 1,15 y vaut 1,1499999999999999112.
RELIABLE_DIGITS = 15


def format_number(value: float) -> str:
    """Passe par `Decimal`, car Python écrit « 1e-05 » pour un très petit nombre."""
    return f"{Decimal(repr(value)).normalize():f}".replace(".", ",")


def format_automatic_number(value: float | None) -> str:
    """Écarte les chiffres dus au calcul : la médiane de 0,1 et 0,2 est « 0,15 »."""
    if value is None:
        return f"auto : {NO_RESULT}"
    return f"auto : {format_number(float(f'{value:.{RELIABLE_DIGITS}g}'))}"


def format_value(value: float | str) -> str:
    return value if isinstance(value, str) else format_number(value)


def round_result(value: float, decimals: int) -> Decimal:
    """Éloigne une moitié de zéro, comme le tableur. `round` donnerait 1,1 pour 1,15."""
    reliable = Decimal(f"{value:.{RELIABLE_DIGITS}g}")
    rounded = reliable.quantize(Decimal(1).scaleb(-decimals), ROUND_HALF_UP)
    # Sans cela, -0,04 s'afficherait « -0,0 ».
    return rounded if rounded else abs(rounded)


def format_result(summary_type: SummaryType, value: float | None, decimals: int) -> str:
    if value is None:
        return NO_RESULT
    rounded = round_result(value, decimals)
    sign = "+" if summary_type == "change" and rounded > 0 else ""
    return f"{sign}{rounded:f}".replace(".", ",")


def format_day_number(day: date) -> str:
    return "1er" if day.day == 1 else str(day.day)


def format_day(day: date) -> str:
    month = MONTHS[day.month - 1]
    return f"{WEEKDAYS[day.weekday()]} {format_day_number(day)} {month} {day.year}"


def format_count(count: int) -> str:
    """Sépare les milliers par une espace insécable : « 1 105 »."""
    return f"{count:,}".replace(",", "\u202f")


def describe_loss(days: Collection[date]) -> str:
    """Dit ce qu'effacerait la suppression d'une mesure relevée ces jours-là."""
    if not days:
        return "Elle n'a aucune valeur."
    first_day, last_day = format_day(min(days)), format_day(max(days))
    if len(days) == 1:
        return f"Sa seule valeur, du {first_day}, sera effacée."
    return (
        f"Ses {format_count(len(days))} valeurs, du {first_day} au {last_day}, "
        "seront effacées."
    )


def label_measure_deletion(value_count: int) -> str:
    """Le bouton dit ce qu'il efface, pour qu'on ne le presse pas machinalement."""
    if value_count == 0:
        return "Supprimer la mesure"
    if value_count == 1:
        return "Supprimer la mesure et sa valeur"
    return f"Supprimer la mesure et ses {format_count(value_count)} valeurs"


def find_period_start(period_type: PeriodType, day: date) -> date:
    if period_type == "week":
        return day - timedelta(days=day.weekday())
    if period_type == "month":
        return day.replace(day=1)
    return day.replace(month=1, day=1)


def find_period_end(period_type: PeriodType, start_day: date) -> date:
    if period_type == "week":
        return start_day + timedelta(days=6)
    if period_type == "month":
        last_day = monthrange(start_day.year, start_day.month)[1]
        return start_day.replace(day=last_day)
    return start_day.replace(month=12, day=31)


def is_period_incomplete(period_type: PeriodType, start_day: date, today: date) -> bool:
    return find_period_end(period_type, start_day) >= today


def format_period(period_type: PeriodType, start_day: date) -> str:
    if period_type == "week":
        # L'année ISO, qui peut différer de celle du lundi.
        year, week, _ = start_day.isocalendar()
        return f"{year:04}-S{week:02}"
    year_and_month = start_day.isoformat()[:7]
    return year_and_month if period_type == "month" else year_and_month[:4]


def format_week_days(monday: date) -> str:
    """Ne répète pas le mois ni l'année s'ils sont les mêmes aux deux bouts."""
    sunday = find_period_end("week", monday)
    start, end = (
        [format_day_number(day), MONTHS[day.month - 1], str(day.year)]
        for day in (monday, sunday)
    )
    if monday.year != sunday.year:
        kept = start
    elif monday.month != sunday.month:
        kept = start[:2]
    else:
        kept = start[:1]
    return f"du {' '.join(kept)} au {' '.join(end)}"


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
