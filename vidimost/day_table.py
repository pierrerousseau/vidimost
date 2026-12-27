"""Tableau des journées : une ligne par jour, une colonne par mesure."""

from collections.abc import Mapping, Sequence
from datetime import date
from typing import TypedDict

from vidimost.display import NO_RESULT, WEEKDAYS, format_number
from vidimost.repository import Measure, MeasureGroup


class DayGroupHeading(TypedDict):
    name: str
    measures: list[Measure]


class DayRow(TypedDict):
    day: date
    weekday: str
    cells: list[str]


def make_day_headings(
    groups: Sequence[MeasureGroup], measures: Sequence[Measure]
) -> list[DayGroupHeading]:
    """Garde toutes les mesures de type nombre, car une valeur n'est pas un résumé."""
    headings: list[DayGroupHeading] = [
        {
            "name": group["name"],
            "measures": [
                measure
                for measure in measures
                if measure["group_id"] == group["id"]
                and measure["value_type"] == "number"
            ],
        }
        for group in groups
    ]
    return [heading for heading in headings if heading["measures"]]


def make_day_rows(
    headings: Sequence[DayGroupHeading], days: Mapping[date, Mapping[int, float]]
) -> list[DayRow]:
    measure_ids = [measure["id"] for group in headings for measure in group["measures"]]
    return [
        {
            "day": day,
            "weekday": WEEKDAYS[day.weekday()],
            "cells": [
                format_number(values[id]) if id in values else NO_RESULT
                for id in measure_ids
            ],
        }
        for day, values in days.items()
    ]
