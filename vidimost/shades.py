"""Nuance des cases d'un tableau, selon la place d'un nombre parmi les autres."""

from collections.abc import Collection
from statistics import median
from typing import TypedDict

from vidimost.repository import ColorChoice

# Nuances entre le milieu et un extrême. Un nombre pair : à mi-chemin, il y en a une.
# Chacune a sa classe dans style.css.
SHADE_COUNT = 20


class Scale(TypedDict):
    """Nombres qui ont la couleur basse, celle du milieu et la couleur haute."""

    low: float
    middle: float
    high: float


class Cell(TypedDict):
    text: str
    # Classes CSS, ou un texte vide si la case n'est pas colorée.
    shade: str


def make_value_scale(values: Collection[float]) -> Scale:
    """Suppose au moins une valeur."""
    low, middle, high = min(values), median(values), max(values)
    # Une médiane égale à un extrême ne laisserait aucune nuance de ce côté.
    is_between = low < middle < high
    return {
        "low": low,
        "middle": middle if is_between else (low + high) / 2,
        "high": high,
    }


def make_change_scale(lowest: float, highest: float) -> Scale:
    """Garde zéro au milieu, même si toutes les progressions sont du même côté."""
    return {"low": lowest, "middle": 0, "high": highest}


def find_shade_number(value: float, middle: float, extreme: float) -> int:
    """Rend 0 au milieu, et `SHADE_COUNT` à l'extrême ou au-delà."""
    # Toutes les valeurs sont égales.
    if extreme == middle:
        return 0
    distance = (value - middle) / (extreme - middle)
    return round(min(distance, 1) * SHADE_COUNT)


def find_shade(value: float, scale: Scale, colors: ColorChoice) -> str:
    """Rend les classes CSS d'une case, ou un texte vide si elle n'est pas colorée."""
    is_low = value < scale["middle"]
    number = find_shade_number(
        value, scale["middle"], scale["low"] if is_low else scale["high"]
    )
    extreme_color = colors["low_color"] if is_low else colors["high_color"]
    middle_color = colors["middle_color"]
    # Le blanc est la couleur par défaut de la feuille de style.
    middle_class = f"middle-{middle_color}" if middle_color else ""
    extreme_class = f"extreme-{extreme_color}" if extreme_color else ""
    if not number or not (middle_class or extreme_class):
        return middle_class
    return " ".join(filter(None, [middle_class, extreme_class, f"shade-{number}"]))
