"""Tableau des journées : une ligne par jour, une colonne par mesure."""

from collections.abc import Mapping, Sequence
from datetime import date
from typing import TypedDict

from vidimost.display import NO_RESULT, WEEKDAYS, format_number
from vidimost.repository import ColorChoice, DayComments, Measure, MeasureGroup
from vidimost.shades import Cell, Scale, find_shade


class DayGroupHeading(TypedDict):
    name: str
    measures: list[Measure]


class DayRow(TypedDict):
    day: date
    weekday: str
    # `None` quand la journée n'est pas commentée.
    comments: DayComments | None
    cells: list[Cell]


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


def make_day_cell(
    value: float | None, scale: Scale | None, colors: ColorChoice
) -> Cell:
    if value is None:
        return {"text": NO_RESULT, "shade": ""}
    return {
        "text": format_number(value),
        "shade": find_shade(value, scale, colors) if scale else "",
    }


def make_day_rows(
    headings: Sequence[DayGroupHeading],
    days: Mapping[date, Mapping[int, float]],
    scales: Mapping[int, Scale],
    colors: Mapping[int, ColorChoice],
    comments: Mapping[date, DayComments],
) -> list[DayRow]:
    """Une mesure sans couleur n'a pas besoin d'échelle."""
    measure_ids = [measure["id"] for group in headings for measure in group["measures"]]
    return [
        {
            "day": day,
            "weekday": WEEKDAYS[day.weekday()],
            "comments": comments.get(day),
            "cells": [
                make_day_cell(values.get(id), scales.get(id), colors[id])
                for id in measure_ids
            ],
        }
        for day, values in days.items()
    ]
