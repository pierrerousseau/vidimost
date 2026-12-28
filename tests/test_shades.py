import pytest

from vidimost.repository import ColorChoice
from vidimost.shades import (
    Scale,
    find_shade,
    make_change_scale,
    make_value_scale,
)

RED_TO_GREEN: ColorChoice = {
    "low_color": "red",
    "middle_color": None,
    "high_color": "green",
}
RED_AROUND_GREEN: ColorChoice = {
    "low_color": "red",
    "middle_color": "green",
    "high_color": "red",
}
WHITE: ColorChoice = {"low_color": None, "middle_color": None, "high_color": None}


@pytest.mark.parametrize(
    ("values", "scale"),
    [
        # L'ordre des valeurs ne compte pas.
        ([10, 5, 7], {"low": 5, "middle": 7, "high": 10}),
        ([1, 2, 4, 10], {"low": 1, "middle": 3, "high": 10}),
        # La médiane est aussi la plus petite, puis la plus grande valeur.
        ([0, 0, 0, 8], {"low": 0, "middle": 4, "high": 8}),
        ([-6, 2, 2], {"low": -6, "middle": -2, "high": 2}),
        ([3, 3], {"low": 3, "middle": 3, "high": 3}),
    ],
)
def test_make_value_scale(values: list[float], scale: Scale) -> None:
    assert make_value_scale(values) == scale


@pytest.mark.parametrize(
    ("value", "shade"),
    [
        (5, "extreme-red shade-20"),
        (6, "extreme-red shade-10"),
        (7, ""),
        (8.5, "extreme-green shade-10"),
        (10, "extreme-green shade-20"),
        # Hors de l'échelle, comme une moyenne pondérée avec un poids négatif.
        (-40, "extreme-red shade-20"),
        (99, "extreme-green shade-20"),
    ],
)
def test_shade_grows_from_the_middle_to_the_extremes(value: float, shade: str) -> None:
    assert find_shade(value, make_value_scale([5, 7, 10]), RED_TO_GREEN) == shade


@pytest.mark.parametrize(
    ("value", "shade"),
    [
        (5, "middle-green extreme-red shade-20"),
        (7, "middle-green"),
        (8.5, "middle-green extreme-red shade-10"),
        (10, "middle-green extreme-red shade-20"),
    ],
)
def test_middle_can_have_its_own_color(value: float, shade: str) -> None:
    assert find_shade(value, make_value_scale([5, 7, 10]), RED_AROUND_GREEN) == shade


def test_white_position_stays_white() -> None:
    scale = make_value_scale([5, 7, 10])
    only_high: ColorChoice = {**WHITE, "high_color": "blue"}
    assert find_shade(5, scale, only_high) == ""
    assert find_shade(10, scale, only_high) == "extreme-blue shade-20"
    # La couleur du milieu s'efface jusqu'au blanc.
    only_middle: ColorChoice = {**WHITE, "middle_color": "blue"}
    assert find_shade(7, scale, only_middle) == "middle-blue"
    assert find_shade(10, scale, only_middle) == "middle-blue shade-20"
    assert [find_shade(value, scale, WHITE) for value in (5, 7, 10)] == ["", "", ""]


def test_equal_values_have_the_middle_color() -> None:
    scale = make_value_scale([0.1, 0.1])
    # Une moyenne pondérée peut s'écarter un peu de valeurs pourtant égales.
    for value in (0.1, 0.1 + 1e-17, 0.10000000000000002, 0.09999999999999999):
        assert find_shade(value, scale, RED_AROUND_GREEN) == "middle-green"
        assert find_shade(value, scale, RED_TO_GREEN) == ""


@pytest.mark.parametrize(
    ("lowest", "highest", "shades"),
    [
        (-4, 10, {-4: "extreme-red shade-20", 0: "", 10: "extreme-green shade-20"}),
        # Que des hausses : la plus faible reste verte.
        (2, 8, {2: "extreme-green shade-5", 8: "extreme-green shade-20"}),
        (-8, -2, {-8: "extreme-red shade-20", -2: "extreme-red shade-5"}),
        (5, 5, {5: "extreme-green shade-20"}),
        (0, 0, {0: ""}),
    ],
)
def test_changes_have_zero_in_the_middle(
    lowest: float, highest: float, shades: dict[float, str]
) -> None:
    scale = make_change_scale(lowest, highest)
    found = {value: find_shade(value, scale, RED_TO_GREEN) for value in shades}
    assert found == shades
