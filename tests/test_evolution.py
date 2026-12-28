from datetime import date

import pytest

from vidimost.evolution import (
    choose_summary_type,
    list_period_starts,
    make_day_points,
    make_period_points,
    pick_period_values,
    subtract_months,
)
from vidimost.repository import (
    PeriodResults,
    PeriodType,
    SimpleSummaryType,
    SummaryChoice,
    SummaryType,
)

TODAY = date(2026, 3, 15)


@pytest.mark.parametrize(
    ("day", "months", "expected"),
    [
        (date(2026, 3, 15), 12, date(2025, 3, 15)),
        (date(2026, 3, 15), 3, date(2025, 12, 15)),
        (date(2026, 12, 31), 12, date(2025, 12, 31)),
        # Le mois d'arrivée est plus court.
        (date(2024, 2, 29), 12, date(2023, 2, 28)),
        (date(2026, 5, 31), 3, date(2026, 2, 28)),
    ],
)
def test_subtract_months_keeps_the_day_when_it_exists(
    day: date, months: int, expected: date
) -> None:
    assert subtract_months(day, months) == expected


def test_day_points_cover_every_day_and_keep_zero() -> None:
    values = {
        date(2026, 2, 27): 7.25,
        date(2026, 3, 1): 0.0,
        # Hors de la période choisie.
        date(2026, 3, 2): 9.0,
    }
    points = make_day_points(values, date(2026, 2, 27), date(2026, 3, 1))
    assert [(point["name"], point["value"], point["text"]) for point in points] == [
        ("vendredi 27 février 2026", 7.25, "7,25"),
        ("samedi 28 février 2026", None, "–"),
        ("dimanche 1er mars 2026", 0, "0"),
    ]
    assert not any(point["is_incomplete"] for point in points)


@pytest.mark.parametrize(
    ("period_type", "start", "end", "expected"),
    [
        # Les périodes entamées aux deux bouts sont gardées.
        (
            "week",
            date(2025, 1, 1),
            date(2025, 1, 13),
            [date(2024, 12, 30), date(2025, 1, 6), date(2025, 1, 13)],
        ),
        (
            "month",
            date(2024, 12, 31),
            date(2025, 2, 1),
            [date(2024, 12, 1), date(2025, 1, 1), date(2025, 2, 1)],
        ),
        (
            "year",
            date(2024, 6, 1),
            date(2025, 6, 1),
            [date(2024, 1, 1), date(2025, 1, 1)],
        ),
    ],
)
def test_period_starts_follow_each_other(
    period_type: PeriodType, start: date, end: date, expected: list[date]
) -> None:
    assert list(list_period_starts(period_type, start, end)) == expected


def make_results(mean: float, change: float | None) -> PeriodResults:
    return {
        "mean": mean,
        "min": mean,
        "max": mean,
        "change": change,
        "weighted_mean": None,
    }


def test_pick_period_values_leaves_out_missing_results() -> None:
    january, february = date(2026, 1, 1), date(2026, 2, 1)
    results = {
        (january, 1): make_results(1200, None),
        (february, 1): make_results(1230, 30),
        (february, 2): make_results(5, 5),
    }
    assert pick_period_values(results, 1, "mean") == {january: 1200, february: 1230}
    assert pick_period_values(results, 1, "change") == {february: 30}
    assert pick_period_values(results, 1, "weighted_mean") == {}


def test_period_points_are_shown_as_in_the_summary_table() -> None:
    values = {date(2026, 1, 1): 29.96, date(2026, 3, 1): -12.0}
    points = make_period_points(
        "month", "change", 1, values, date(2026, 1, 20), TODAY, TODAY
    )
    assert points == [
        {
            "day": date(2026, 1, 1),
            "name": "2026-01",
            "value": 29.96,
            "text": "+30,0",
            "is_incomplete": False,
        },
        {
            "day": date(2026, 2, 1),
            "name": "2026-02",
            "value": None,
            "text": "–",
            "is_incomplete": False,
        },
        {
            "day": date(2026, 3, 1),
            "name": "2026-03",
            "value": -12.0,
            "text": "-12,0",
            "is_incomplete": True,
        },
    ]


def test_week_points_give_their_days() -> None:
    day = date(2025, 1, 1)
    points = make_period_points("week", "mean", 0, {}, day, day, TODAY)
    assert [point["name"] for point in points] == [
        "2025-S01, du 30 décembre 2024 au 5 janvier 2025"
    ]


@pytest.mark.parametrize(
    ("chosen_types", "weight_id", "asked_type", "expected"),
    [
        (["change", "max"], 2, None, "max"),
        ([], 2, None, "weighted_mean"),
        ([], None, None, "mean"),
        (["max"], None, "min", "min"),
        (["max"], 2, "weighted_mean", "weighted_mean"),
        (["max"], None, "weighted_mean", "max"),
    ],
)
def test_summary_type_is_the_asked_one_or_the_first_chosen(
    chosen_types: list[SimpleSummaryType],
    weight_id: int | None,
    asked_type: SummaryType | None,
    expected: SummaryType,
) -> None:
    choice: SummaryChoice = {
        "summary_types": set(chosen_types),
        "weight_id": weight_id,
    }
    assert choose_summary_type(choice, asked_type) == expected
