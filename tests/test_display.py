from datetime import date, timedelta

import pytest

from vidimost.display import (
    describe_loss,
    find_period_start,
    format_automatic_number,
    format_day,
    format_number,
    format_period,
    format_result,
    format_week_days,
    is_period_incomplete,
    label_measure_deletion,
)
from vidimost.repository import PeriodType, SummaryType


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (0.0, "0"),
        (12.5, "12,5"),
        (-3.0, "-3"),
        (1200.0, "1200"),
        (0.00001, "0,00001"),
        (123456789012345.0, "123456789012345"),
        (0.1, "0,1"),
    ],
)
def test_format_number(value: float, expected: str) -> None:
    assert format_number(value) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (4.2, "auto : 4,2"),
        (-12000, "auto : -12000"),
        (0, "auto : 0"),
        # Python calcule 0,15000000000000002.
        ((0.1 + 0.2) / 2, "auto : 0,15"),
        (None, "auto : –"),
    ],
)
def test_format_automatic_number(value: float | None, expected: str) -> None:
    assert format_automatic_number(value) == expected


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        (date(2026, 12, 27), "dimanche 27 décembre 2026"),
        (date(2024, 1, 1), "lundi 1er janvier 2024"),
    ],
)
def test_format_day(day: date, expected: str) -> None:
    assert format_day(day) == expected


@pytest.mark.parametrize(
    ("value", "decimals", "expected"),
    [
        ((1.1 + 1.2) / 2, 1, "1,2"),
        ((1.1 + 1.2) / 2, 3, "1,150"),
        (-1.15, 1, "-1,2"),
        (1.1499999999999999, 1, "1,2"),
        (1.149, 1, "1,1"),
        (2.5, 0, "3"),
        (7.0, 0, "7"),
        (0.0, 2, "0,00"),
        (-0.04, 1, "0,0"),
        (1e-7, 10, "0,0000001000"),
        (123456789012345.0, 10, "123456789012345,0000000000"),
        (None, 1, "–"),
    ],
)
def test_format_result(value: float | None, decimals: int, expected: str) -> None:
    assert format_result("mean", value, decimals) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (30.0, "+30,0"),
        (1230.3 - 1200.1, "+30,2"),
        (-12.0, "-12,0"),
        (0.0, "0,0"),
        (0.04, "0,0"),
        (None, "–"),
    ],
)
def test_format_change_shows_its_sign(value: float | None, expected: str) -> None:
    assert format_result("change", value, 1) == expected


@pytest.mark.parametrize("summary_type", ["mean", "min", "max", "weighted_mean"])
def test_only_a_change_has_a_plus_sign(summary_type: SummaryType) -> None:
    assert format_result(summary_type, 30.0, 0) == "30"


@pytest.mark.parametrize(
    ("period_type", "start_day", "expected"),
    [
        ("week", date(2026, 3, 9), "2026-S11"),
        ("week", date(2024, 12, 30), "2025-S01"),
        ("week", date(2020, 12, 28), "2020-S53"),
        ("month", date(2026, 3, 1), "2026-03"),
        ("year", date(2026, 1, 1), "2026"),
    ],
)
def test_format_period(period_type: PeriodType, start_day: date, expected: str) -> None:
    assert format_period(period_type, start_day) == expected


@pytest.mark.parametrize(
    ("monday", "expected"),
    [
        (date(2026, 3, 9), "du 9 au 15 mars 2026"),
        (date(2026, 6, 1), "du 1er au 7 juin 2026"),
        (date(2026, 3, 30), "du 30 mars au 5 avril 2026"),
        (date(2024, 12, 30), "du 30 décembre 2024 au 5 janvier 2025"),
    ],
)
def test_format_week_days(monday: date, expected: str) -> None:
    assert format_week_days(monday) == expected


@pytest.mark.parametrize(
    ("period_type", "day", "expected"),
    [
        ("week", date(2025, 1, 5), date(2024, 12, 30)),
        ("week", date(2024, 12, 30), date(2024, 12, 30)),
        ("month", date(2024, 2, 29), date(2024, 2, 1)),
        ("year", date(2026, 12, 31), date(2026, 1, 1)),
    ],
)
def test_find_period_start(period_type: PeriodType, day: date, expected: date) -> None:
    assert find_period_start(period_type, day) == expected


@pytest.mark.parametrize(
    ("period_type", "start_day", "last_day"),
    [
        ("week", date(2026, 3, 9), date(2026, 3, 15)),
        ("month", date(2024, 2, 1), date(2024, 2, 29)),
        ("month", date(2026, 12, 1), date(2026, 12, 31)),
        ("year", date(2026, 1, 1), date(2026, 12, 31)),
    ],
)
def test_period_is_incomplete_until_its_last_day_has_passed(
    period_type: PeriodType, start_day: date, last_day: date
) -> None:
    next_day = last_day + timedelta(days=1)
    assert is_period_incomplete(period_type, start_day, start_day)
    assert is_period_incomplete(period_type, start_day, last_day)
    assert not is_period_incomplete(period_type, start_day, next_day)


@pytest.mark.parametrize(
    ("days", "expected"),
    [
        ([], "Elle n'a aucune valeur."),
        (
            [date(2025, 3, 1)],
            "Sa seule valeur, du samedi 1er mars 2025, sera effacée.",
        ),
        (
            # Dans le désordre, comme la base peut les rendre.
            [date(2025, 1, 2), date(2025, 1, 3), date(2025, 1, 1)],
            "Ses 3 valeurs, du mercredi 1er janvier 2025 au vendredi 3 janvier 2025, "
            + "seront effacées.",
        ),
        (
            [date(2025, 1, 1) + timedelta(days=offset) for offset in range(1105)],
            "Ses 1\u202f105 valeurs, du mercredi 1er janvier 2025 au lundi 10 janvier "
            + "2028, seront effacées.",
        ),
    ],
)
def test_describe_loss(days: list[date], expected: str) -> None:
    assert describe_loss(days) == expected


@pytest.mark.parametrize(
    ("value_count", "expected"),
    [
        (0, "Supprimer la mesure"),
        (1, "Supprimer la mesure et sa valeur"),
        (1105, "Supprimer la mesure et ses 1\u202f105 valeurs"),
    ],
)
def test_label_measure_deletion(value_count: int, expected: str) -> None:
    assert label_measure_deletion(value_count) == expected
