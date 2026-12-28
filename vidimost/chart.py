"""Positions et graduations d'un graphique, dessiné en SVG par la page (ADR-0008)."""

from collections.abc import Iterator, Sequence
from datetime import date, timedelta
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal
from itertools import groupby, islice
from typing import Literal, TypedDict

from vidimost.display import format_number, format_period
from vidimost.evolution import Point, list_period_starts

# Taille du dessin, dans l'unité du SVG. La page l'agrandit à la largeur disponible.
WIDTH = 1000
HEIGHT = 400
# Place laissée autour de la courbe, pour l'unité, les points des bords et les dates.
MARGIN_TOP = 40
MARGIN_RIGHT = 45
MARGIN_BOTTOM = 40
# Une date est centrée sur son repère : la moitié dépasse aussi du bord gauche.
MARGIN_LEFT_MIN = MARGIN_RIGHT
# Place d'un caractère d'une graduation, et espace qui la sépare de la courbe.
CHARACTER_WIDTH = 9
LABEL_GAP = 20
# Nombre d'écarts visés entre les graduations de l'axe vertical.
VALUE_INTERVALS = 5
# Écarts ronds entre deux graduations, à une puissance de dix près.
ROUND_STEPS = (Decimal(1), Decimal(2), Decimal(5), Decimal(10))
# Au-delà, les dates se toucheraient.
DATE_TICKS_MAX = 8

type DateUnit = Literal["day", "month", "year"]

# Écarts possibles entre deux dates graduées, du plus court au plus long. Le dernier
# suffit pour près de 4 000 ans.
DATE_STEPS: tuple[tuple[DateUnit, int], ...] = (
    *(("day", 1), ("day", 2), ("day", 7), ("day", 14)),
    *(("month", 1), ("month", 2), ("month", 3), ("month", 6)),
    *(("year", 1), ("year", 2), ("year", 5), ("year", 10), ("year", 50)),
    ("year", 500),
)


class Tick(TypedDict):
    position: float
    label: str


class PlottedPoint(TypedDict):
    x: float
    y: float
    point: Point


class Chart(TypedDict):
    # Bord gauche de la courbe, qui dépend de la largeur des graduations.
    left: float
    # Seulement les points qui ont une valeur.
    points: list[PlottedPoint]
    # Une ligne par suite de valeurs sans absence, au format de `polyline`.
    lines: list[str]
    value_ticks: list[Tick]
    date_ticks: list[Tick]


def choose_step(extent: Decimal) -> Decimal:
    """Rend l'écart rond qui donne de deux à cinq intervalles sur `extent`."""
    smallest = extent / VALUE_INTERVALS
    return next(
        step
        for multiplier in ROUND_STEPS
        if (step := multiplier.scaleb(smallest.adjusted())) >= smallest
    )


def list_value_ticks(low: float, high: float) -> list[float]:
    """Calcule en `Decimal`, car trois fois 0,1 donne 0,30000000000000004."""
    if low == high:
        return [low]
    first, last = Decimal(repr(low)), Decimal(repr(high))
    step = choose_step(last - first)
    start = int((first / step).to_integral_value(ROUND_CEILING))
    stop = int((last / step).to_integral_value(ROUND_FLOOR))
    return [float(index * step) for index in range(start, stop + 1)]


def list_dates(unit: DateUnit, step: int, first: date, last: date) -> Iterator[date]:
    if unit == "day":
        for index in range(0, (last - first).days + 1, step):
            yield first + timedelta(days=index)
        return
    for day in list_period_starts(unit, first, last):
        rank = day.month - 1 if unit == "month" else day.year
        if day >= first and rank % step == 0:
            yield day


def list_date_ticks(first: date, last: date) -> list[tuple[date, str]]:
    """Garde l'écart le plus court dont les dates tiennent sur l'axe."""
    # Une date de trop suffit pour écarter un choix, sans les calculer toutes.
    choices: Iterator[tuple[DateUnit, list[date]]] = (
        (unit, list(islice(list_dates(unit, step, first, last), DATE_TICKS_MAX + 1)))
        for unit, step in DATE_STEPS
    )
    unit, days = next(choice for choice in choices if len(choice[1]) <= DATE_TICKS_MAX)
    return [
        (day, day.isoformat() if unit == "day" else format_period(unit, day))
        for day in days
    ]


def scale(
    value: float, bounds: tuple[float, float], positions: tuple[float, float]
) -> float:
    """Place une valeur entre deux positions, ou au milieu si les bornes sont égales."""
    low, high = bounds
    start, end = positions
    ratio = (value - low) / (high - low) if high > low else 0.5
    return round(start + ratio * (end - start), 1)


def make_chart(points: Sequence[Point]) -> Chart:
    """Suppose au moins une valeur. L'axe des dates couvre aussi les absences."""
    values = [point["value"] for point in points if point["value"] is not None]
    value_bounds = min(values), max(values)
    first, last = points[0]["day"], points[-1]["day"]
    date_bounds = first.toordinal(), last.toordinal()
    ticks = [(value, format_number(value)) for value in list_value_ticks(*value_bounds)]
    label_length = max(len(label) for _, label in ticks)
    left = max(MARGIN_LEFT_MIN, LABEL_GAP + CHARACTER_WIDTH * label_length)

    def place_date(day: date) -> float:
        return scale(day.toordinal(), date_bounds, (left, WIDTH - MARGIN_RIGHT))

    def place_value(value: float) -> float:
        # L'axe vertical du SVG va de haut en bas.
        return scale(value, value_bounds, (HEIGHT - MARGIN_BOTTOM, MARGIN_TOP))

    runs: list[list[PlottedPoint]] = [
        [
            {"x": place_date(point["day"]), "y": place_value(value), "point": point}
            for point in run
            if (value := point["value"]) is not None
        ]
        for has_value, run in groupby(points, lambda point: point["value"] is not None)
        if has_value
    ]
    return {
        "left": left,
        "points": [plotted for run in runs for plotted in run],
        "lines": [
            " ".join(f"{plotted['x']},{plotted['y']}" for plotted in run)
            for run in runs
            if len(run) > 1
        ],
        "value_ticks": [
            {"position": place_value(value), "label": label} for value, label in ticks
        ],
        "date_ticks": [
            {"position": place_date(day), "label": label}
            for day, label in list_date_ticks(first, last)
        ],
    }
