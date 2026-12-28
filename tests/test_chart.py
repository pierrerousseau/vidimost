from datetime import date, timedelta

import pytest

from vidimost.chart import (
    CHARACTER_WIDTH,
    HEIGHT,
    MARGIN_BOTTOM,
    MARGIN_RIGHT,
    MARGIN_TOP,
    WIDTH,
    Chart,
    list_date_ticks,
    list_value_ticks,
    make_chart,
)
from vidimost.evolution import Point, make_day_points

START = date(2026, 3, 9)
TOP, BOTTOM, RIGHT = MARGIN_TOP, HEIGHT - MARGIN_BOTTOM, WIDTH - MARGIN_RIGHT


def chart_days(*values: float | None) -> Chart:
    """Dessine une valeur par jour, à partir du 9 mars 2026."""
    days = {START + timedelta(days=index): value for index, value in enumerate(values)}
    known = {day: value for day, value in days.items() if value is not None}
    return make_chart(make_day_points(known, START, max(days)))


def test_missing_value_breaks_the_line_and_is_not_zero() -> None:
    chart = chart_days(1, 2, None, 4, None, 3, 2)
    assert len(chart["lines"]) == 2
    assert [line.count(",") for line in chart["lines"]] == [2, 2]
    # La valeur isolée n'a pas de ligne, mais garde son point.
    assert [plotted["point"]["value"] for plotted in chart["points"]] == [1, 2, 4, 3, 2]
    assert [plotted["y"] for plotted in chart["points"]][:3] == [
        BOTTOM,
        pytest.approx(BOTTOM - (BOTTOM - TOP) / 3, abs=0.1),
        TOP,
    ]


def test_dates_are_placed_in_proportion_to_time() -> None:
    chart = chart_days(1, 5, None, None, 3)
    left = chart["left"]
    assert [plotted["x"] for plotted in chart["points"]] == [
        left,
        pytest.approx(left + (RIGHT - left) / 4, abs=0.1),
        RIGHT,
    ]


def test_months_of_different_lengths_are_not_evenly_spaced() -> None:
    points: list[Point] = [
        {"day": day, "name": "", "value": 1, "text": "1", "is_incomplete": False}
        for day in (date(2026, 1, 1), date(2026, 2, 1), date(2026, 3, 1))
    ]
    first, second, third = (plotted["x"] for plotted in make_chart(points)["points"])
    assert (second - first) / (third - first) == pytest.approx(31 / 59, abs=0.001)


def test_axis_covers_missing_values_at_both_ends() -> None:
    points = make_day_points({date(2026, 3, 11): 5}, START, date(2026, 3, 13))
    chart = make_chart(points)
    assert chart["date_ticks"][0] == {"position": chart["left"], "label": "2026-03-09"}
    assert chart["date_ticks"][-1] == {"position": RIGHT, "label": "2026-03-13"}


def test_small_variation_fills_the_height() -> None:
    chart = chart_days(1200, 1215, 1230)
    assert [plotted["y"] for plotted in chart["points"]] == [
        BOTTOM,
        (BOTTOM + TOP) / 2,
        TOP,
    ]


@pytest.mark.parametrize("values", [(7.5,), (7.5, 7.5, 7.5)])
def test_equal_values_are_in_the_middle(values: tuple[float, ...]) -> None:
    chart = chart_days(*values)
    middle = (BOTTOM + TOP) / 2
    assert {plotted["y"] for plotted in chart["points"]} == {middle}
    assert chart["value_ticks"] == [{"position": middle, "label": "7,5"}]


def test_single_day_is_in_the_middle() -> None:
    chart = chart_days(7.5)
    middle = pytest.approx((chart["left"] + RIGHT) / 2, abs=0.1)
    assert [plotted["x"] for plotted in chart["points"]] == [middle]
    assert chart["date_ticks"] == [{"position": middle, "label": "2026-03-09"}]


def test_first_date_fits_before_the_curve() -> None:
    # Une date est centrée sur son repère, et celle-ci est au bord gauche.
    chart = chart_days(1, 4)
    label = chart["date_ticks"][0]["label"]
    assert label == "2026-03-09"
    assert chart["left"] >= len(label) * CHARACTER_WIDTH / 2


def test_long_labels_push_the_curve() -> None:
    assert (
        chart_days(1, 9)["left"] < chart_days(123456789012344, 123456789012345)["left"]
    )


@pytest.mark.parametrize(
    ("low", "high", "expected"),
    [
        (1200, 1230, [1200, 1210, 1220, 1230]),
        (1203, 1229, [1210, 1220]),
        (0, 0.5, [0, 0.1, 0.2, 0.3, 0.4, 0.5]),
        (-0.3, 0.3, [-0.2, 0, 0.2]),
        (-1500, 8200, [0, 2000, 4000, 6000, 8000]),
        (0.00001, 0.00003, [0.00001, 0.000015, 0.00002, 0.000025, 0.00003]),
        (5, 5, [5]),
    ],
)
def test_value_ticks_are_round(low: float, high: float, expected: list[float]) -> None:
    assert list_value_ticks(low, high) == expected


@pytest.mark.parametrize(
    ("first", "last", "expected"),
    [
        (date(2026, 3, 9), date(2026, 3, 9), ["2026-03-09"]),
        (
            date(2026, 3, 9),
            date(2026, 3, 11),
            ["2026-03-09", "2026-03-10", "2026-03-11"],
        ),
        (
            date(2026, 1, 15),
            date(2026, 6, 15),
            ["2026-02", "2026-03", "2026-04", "2026-05", "2026-06"],
        ),
        (
            date(2025, 3, 15),
            date(2026, 3, 15),
            ["2025-05", "2025-07", "2025-09", "2025-11", "2026-01", "2026-03"],
        ),
        (
            date(2023, 12, 19),
            date(2026, 12, 27),
            ["2024-01", "2024-07", "2025-01", "2025-07", "2026-01", "2026-07"],
        ),
        (date(2005, 6, 1), date(2026, 3, 1), ["2010", "2015", "2020", "2025"]),
        (date.min, date(2026, 3, 1), ["0500", "1000", "1500", "2000"]),
    ],
)
def test_date_ticks_fit_the_extent(
    first: date, last: date, expected: list[str]
) -> None:
    assert [label for _, label in list_date_ticks(first, last)] == expected


@pytest.mark.parametrize("days", [*range(1, 130), 250, 366, 500, 900, 1500, 4000, 9000])
def test_date_ticks_are_never_missing_nor_too_many(days: int) -> None:
    ticks = list_date_ticks(START, START + timedelta(days=days))
    assert 2 <= len(ticks) <= 8
