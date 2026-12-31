from datetime import date

from vidimost.period_comments import gather_comments, gather_period_comments
from vidimost.repository import DayComments

MONDAY = date(2026, 3, 9)
TUESDAY = date(2026, 3, 10)
WEDNESDAY = date(2026, 3, 11)


def make_day(*negative: str, positive: tuple[str, ...] = ()) -> DayComments:
    return {"positive": list(positive), "negative": list(negative)}


def test_same_text_is_gathered_with_its_latest_day_first() -> None:
    days = {MONDAY: make_day("genou"), TUESDAY: make_day("pluie", "genou")}
    assert gather_comments(days, "negative") == [
        {"text": "genou", "days": [TUESDAY, MONDAY]},
        {"text": "pluie", "days": [TUESDAY]},
    ]
    assert gather_comments(days, "positive") == []


def test_latest_comment_comes_first_when_equally_frequent() -> None:
    days = {
        WEDNESDAY: make_day("vent", "froid"),
        MONDAY: make_day("neige"),
        TUESDAY: make_day("pluie"),
    }
    texts = [comment["text"] for comment in gather_comments(days, "negative")]
    # Deux textes de la même journée gardent leur ordre de saisie.
    assert texts == ["vent", "froid", "pluie", "neige"]


def test_different_texts_and_categories_stay_apart() -> None:
    comments = {MONDAY: make_day("mer", "Mer", "mér", positive=("mer",))}
    period = gather_period_comments("week", comments)[MONDAY]
    assert [comment["text"] for comment in period["negative"]] == ["mer", "Mer", "mér"]
    assert period["positive"] == [{"text": "mer", "days": [MONDAY]}]


def test_each_period_has_only_the_comments_of_its_days() -> None:
    december, january = date(2024, 12, 31), date(2025, 1, 5)
    comments = {december: make_day("neige"), january: make_day("pluie")}
    texts = {
        period_type: {
            start_day: [comment["text"] for comment in period["negative"]]
            for start_day, period in gather_period_comments(
                period_type, comments
            ).items()
        }
        for period_type in ("week", "month", "year")
    }
    assert texts == {
        # Une même semaine, à cheval sur les deux années.
        "week": {date(2024, 12, 30): ["pluie", "neige"]},
        "month": {date(2024, 12, 1): ["neige"], date(2025, 1, 1): ["pluie"]},
        "year": {date(2024, 1, 1): ["neige"], date(2025, 1, 1): ["pluie"]},
    }
