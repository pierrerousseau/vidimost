from datetime import date

import pytest

from vidimost.display import format_day, format_number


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
    ("day", "expected"),
    [
        (date(2026, 12, 27), "dimanche 27 décembre 2026"),
        (date(2024, 1, 1), "lundi 1er janvier 2024"),
    ],
)
def test_format_day(day: date, expected: str) -> None:
    assert format_day(day) == expected
