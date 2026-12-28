import pytest

from vidimost.repository import ColorChoice, Thresholds
from vidimost.shades import (
    Scale,
    find_automatic_numbers,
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


def fix(
    low: float | None = None, middle: float | None = None, high: float | None = None
) -> Thresholds:
    return {"low_threshold": low, "middle_threshold": middle, "high_threshold": high}


AUTOMATIC = fix()


def read_numbers(scale: Scale) -> tuple[float, float, float]:
    return scale["low"], scale["middle"], scale["high"]


@pytest.mark.parametrize(
    ("values", "numbers"),
    [
        # L'ordre des valeurs ne compte pas.
        ([10, 5, 7], (5, 7, 10)),
        ([1, 2, 4, 10], (1, 3, 10)),
        # La médiane est aussi la plus petite, puis la plus grande valeur.
        ([0, 0, 0, 8], (0, 4, 8)),
        ([-6, 2, 2], (-6, -2, 2)),
        ([3, 3], (3, 3, 3)),
    ],
)
def test_automatic_scale_follows_values(
    values: list[float], numbers: tuple[float, float, float]
) -> None:
    assert read_numbers(make_value_scale(values, AUTOMATIC)) == numbers


@pytest.mark.parametrize(
    ("thresholds", "numbers"),
    [
        (fix(6, 7, 8), (6, 7, 8)),
        # Un seul nombre fixé laisse les deux autres automatiques.
        (fix(low=3), (3, 5, 9)),
        (fix(middle=7), (1, 7, 9)),
        (fix(high=6), (1, 5, 6)),
        (fix(low=0), (0, 5, 9)),
        # La médiane, 5, n'est pas entre les deux extrêmes.
        (fix(low=6), (6, 7.5, 9)),
        (fix(low=6, high=9), (6, 7.5, 9)),
        (fix(high=5), (1, 3, 5)),
        # Un nombre fixé est au-delà de toutes les valeurs.
        (fix(low=100), (100, 100, 100)),
        (fix(high=-10), (-10, -10, -10)),
        (fix(middle=100), (1, 100, 100)),
        (fix(middle=-10), (-10, -10, 9)),
        (fix(low=100, middle=200), (100, 200, 200)),
        (fix(middle=-20, high=-10), (-20, -20, -10)),
    ],
)
def test_thresholds_replace_automatic_numbers(
    thresholds: Thresholds, numbers: tuple[float, float, float]
) -> None:
    assert read_numbers(make_value_scale([1, 5, 9], thresholds)) == numbers


@pytest.mark.parametrize(
    ("values", "thresholds", "automatic"),
    [
        ([1, 5, 9], AUTOMATIC, fix(1, 5, 9)),
        # Un champ rempli garde le nombre qu'il aurait s'il était vidé.
        ([1, 5, 9], fix(6, 7, 8), fix(1, 7, 9)),
        ([1, 5, 9], fix(low=6), fix(1, 7.5, 9)),
        ([1, 5, 9], fix(low=100), fix(1, 100, 100)),
        ([], AUTOMATIC, AUTOMATIC),
        ([], fix(6, 7, 8), AUTOMATIC),
    ],
)
def test_find_automatic_numbers(
    values: list[float], thresholds: Thresholds, automatic: Thresholds
) -> None:
    assert find_automatic_numbers(values, thresholds) == automatic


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
    assert (
        find_shade(value, make_value_scale([5, 7, 10], AUTOMATIC), RED_TO_GREEN)
        == shade
    )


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
    assert (
        find_shade(value, make_value_scale([5, 7, 10], AUTOMATIC), RED_AROUND_GREEN)
        == shade
    )


def test_white_position_stays_white() -> None:
    scale = make_value_scale([5, 7, 10], AUTOMATIC)
    only_high: ColorChoice = {**WHITE, "high_color": "blue"}
    assert find_shade(5, scale, only_high) == ""
    assert find_shade(10, scale, only_high) == "extreme-blue shade-20"
    # La couleur du milieu s'efface jusqu'au blanc.
    only_middle: ColorChoice = {**WHITE, "middle_color": "blue"}
    assert find_shade(7, scale, only_middle) == "middle-blue"
    assert find_shade(10, scale, only_middle) == "middle-blue shade-20"
    assert [find_shade(value, scale, WHITE) for value in (5, 7, 10)] == ["", "", ""]


def test_equal_values_have_the_middle_color() -> None:
    scale = make_value_scale([0.1, 0.1], AUTOMATIC)
    # Une moyenne pondérée peut s'écarter un peu de valeurs pourtant égales.
    for value in (0.1, 0.1 + 1e-17, 0.10000000000000002, 0.09999999999999999):
        assert find_shade(value, scale, RED_AROUND_GREEN) == "middle-green"
        assert find_shade(value, scale, RED_TO_GREEN) == ""


@pytest.mark.parametrize(
    ("value", "shade"),
    [
        (4, "extreme-red shade-20"),
        (6, "extreme-red shade-20"),
        (7, ""),
        (7.5, "extreme-green shade-10"),
        (8, "extreme-green shade-20"),
        (12, "extreme-green shade-20"),
    ],
)
def test_shade_follows_thresholds(value: float, shade: str) -> None:
    scale = make_value_scale([4, 7.5, 12], fix(6, 7, 8))
    assert find_shade(value, scale, RED_TO_GREEN) == shade


@pytest.mark.parametrize(
    ("thresholds", "shade"),
    [
        (fix(low=80), "extreme-red shade-20"),
        (fix(low=100), "extreme-red shade-20"),
        (fix(low=100, middle=200), "extreme-red shade-20"),
        (fix(low=100, high=200), "extreme-red shade-20"),
        (fix(high=20), "extreme-green shade-20"),
        (fix(high=10), "extreme-green shade-20"),
        (fix(middle=5, high=10), "extreme-green shade-20"),
        (fix(low=5, high=10), "extreme-green shade-20"),
    ],
)
def test_extreme_beyond_all_values_colors_every_cell(
    thresholds: Thresholds, shade: str
) -> None:
    values = [20, 50, 80]
    scale = make_value_scale(values, thresholds)
    assert {find_shade(value, scale, RED_TO_GREEN) for value in values} == {shade}


def test_rounding_past_a_lone_extreme_keeps_its_side() -> None:
    # Sans décimale, une moyenne de 99,5 s'affiche 100, au-dessus du nombre fixé.
    scale = make_value_scale([99, 99.5], fix(low=99.5))
    assert find_shade(100, scale, RED_TO_GREEN) == "extreme-red shade-20"


def test_middle_beyond_all_values_leaves_one_side() -> None:
    scale = make_value_scale([20, 50, 80], fix(middle=100))
    shades = [find_shade(value, scale, RED_TO_GREEN) for value in (20, 60, 100)]
    assert shades == ["extreme-red shade-20", "extreme-red shade-10", ""]


def test_equal_values_follow_a_threshold() -> None:
    shades = [
        find_shade(5, make_value_scale([5, 5], thresholds), RED_TO_GREEN)
        for thresholds in (fix(low=5), fix(middle=5), fix(high=5))
    ]
    assert shades == ["extreme-red shade-20", "", "extreme-green shade-20"]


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
