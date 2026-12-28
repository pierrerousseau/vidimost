"""Nuance des cases d'un tableau, selon la place d'un nombre parmi les autres."""

from collections.abc import Collection
from statistics import median
from typing import Literal, TypedDict

from vidimost.repository import ColorChoice, Thresholds

type Side = Literal["low", "high"]

# Nuances entre le milieu et un extrême. Un nombre pair : à mi-chemin, il y en a une.
# Chacune a sa classe dans style.css.
SHADE_COUNT = 20


class Scale(TypedDict):
    """Nombres qui ont la couleur basse, celle du milieu et la couleur haute."""

    low: float
    middle: float
    high: float
    # Côté de toutes les cases, quand un extrême fixé est au-delà de toutes les valeurs.
    # Les trois nombres sont alors égaux, et ne suffisent plus à choisir la nuance.
    only_side: Side | None


class Cell(TypedDict):
    text: str
    # Classes CSS, ou un texte vide si la case n'est pas colorée.
    shade: str


def find_middle(values: Collection[float], low: float, high: float) -> float:
    middle = median(values)
    # Une médiane égale à un extrême ne laisserait aucune nuance de ce côté.
    return middle if low < middle < high else (low + high) / 2


def find_only_side(low: float, high: float, thresholds: Thresholds) -> Side | None:
    if low < high:
        return None
    if thresholds["low_threshold"] is not None:
        return "low"
    return "high" if thresholds["high_threshold"] is not None else None


def make_value_scale(values: Collection[float], thresholds: Thresholds) -> Scale:
    """Suppose au moins une valeur, et des nombres fixés qui vont en croissant.

    Un extrême automatique s'arrête au nombre fixé qui est au-delà de toutes les
    valeurs : l'échelle serait sinon à l'envers.
    """
    low, middle, high = (
        thresholds["low_threshold"],
        thresholds["middle_threshold"],
        thresholds["high_threshold"],
    )
    fixed = [number for number in (low, middle, high) if number is not None]
    if low is None:
        low = min([*values, *fixed])
    if high is None:
        high = max([*values, *fixed])
    return {
        "low": low,
        "middle": find_middle(values, low, high) if middle is None else middle,
        "high": high,
        "only_side": find_only_side(low, high, thresholds),
    }


def find_automatic_numbers(
    values: Collection[float], thresholds: Thresholds
) -> Thresholds:
    """Rend le nombre utilisé à chaque place si son champ est vide.

    Les nombres fixés aux deux autres places restent, car ils peuvent le changer. Une
    mesure sans valeur n'a pas de nombre automatique.
    """
    if not values:
        return {
            "low_threshold": None,
            "middle_threshold": None,
            "high_threshold": None,
        }
    return {
        "low_threshold": make_value_scale(
            values, {**thresholds, "low_threshold": None}
        )["low"],
        "middle_threshold": make_value_scale(
            values, {**thresholds, "middle_threshold": None}
        )["middle"],
        "high_threshold": make_value_scale(
            values, {**thresholds, "high_threshold": None}
        )["high"],
    }


def make_change_scale(lowest: float, highest: float) -> Scale:
    """Garde zéro au milieu, même si toutes les progressions sont du même côté."""
    return {"low": lowest, "middle": 0, "high": highest, "only_side": None}


def find_shade_number(value: float, middle: float, extreme: float) -> int:
    """Rend 0 au milieu, et `SHADE_COUNT` à l'extrême ou au-delà."""
    # Toutes les valeurs sont égales.
    if extreme == middle:
        return 0
    distance = (value - middle) / (extreme - middle)
    return round(min(distance, 1) * SHADE_COUNT)


def find_shade(value: float, scale: Scale, colors: ColorChoice) -> str:
    """Rend les classes CSS d'une case, ou un texte vide si elle n'est pas colorée."""
    only_side = scale["only_side"]
    side = only_side or ("low" if value < scale["middle"] else "high")
    number = (
        SHADE_COUNT
        if only_side
        else find_shade_number(value, scale["middle"], scale[side])
    )
    extreme_color = colors["low_color"] if side == "low" else colors["high_color"]
    middle_color = colors["middle_color"]
    # Le blanc est la couleur par défaut de la feuille de style.
    middle_class = f"middle-{middle_color}" if middle_color else ""
    extreme_class = f"extreme-{extreme_color}" if extreme_color else ""
    if not number or not (middle_class or extreme_class):
        return middle_class
    return " ".join(filter(None, [middle_class, extreme_class, f"shade-{number}"]))
