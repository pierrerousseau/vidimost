"""Commentaires d'une période, réunis à partir de ceux de ses journées."""

from collections import defaultdict
from collections.abc import Mapping
from datetime import date
from typing import TypedDict

from vidimost.display import find_period_start
from vidimost.repository import CommentCategory, DayComments, PeriodType


class RepeatedComment(TypedDict):
    text: str
    # De la plus récente à la plus ancienne.
    days: list[date]


type PeriodComments = dict[CommentCategory, list[RepeatedComment]]


def gather_comments(
    days: Mapping[date, DayComments], category: CommentCategory
) -> list[RepeatedComment]:
    """Réunit les textes identiques. Les plus fréquents, puis les plus récents."""
    days_by_text: defaultdict[str, list[date]] = defaultdict(list)
    for day in sorted(days, reverse=True):
        for text in days[day][category]:
            days_by_text[text].append(day)
    comments: list[RepeatedComment] = [
        {"text": text, "days": text_days} for text, text_days in days_by_text.items()
    ]
    # À égalité, le tri garde l'ordre actuel, donc le plus récent d'abord.
    return sorted(comments, key=lambda comment: len(comment["days"]), reverse=True)


def gather_period_comments(
    period_type: PeriodType, comments: Mapping[date, DayComments]
) -> dict[date, PeriodComments]:
    """Rend les commentaires de chaque période qui en a, par premier jour."""
    periods: defaultdict[date, dict[date, DayComments]] = defaultdict(dict)
    for day, day_comments in comments.items():
        periods[find_period_start(period_type, day)][day] = day_comments
    return {
        start_day: {
            "positive": gather_comments(days, "positive"),
            "negative": gather_comments(days, "negative"),
        }
        for start_day, days in periods.items()
    }
