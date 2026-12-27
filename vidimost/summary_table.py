"""Tableau des résumés : une ligne par période, une colonne par résumé choisi."""

from collections.abc import Mapping, Sequence
from datetime import date
from typing import TypedDict

from vidimost.display import (
    SUMMARY_TYPE_LABELS,
    format_period,
    format_result,
    format_week_days,
    is_period_incomplete,
)
from vidimost.repository import (
    Measure,
    MeasureGroup,
    PeriodResults,
    PeriodType,
    SummaryChoice,
    SummaryType,
)


class MeasureHeading(TypedDict):
    measure_id: int
    name: str
    unit: str | None
    decimals: int
    # Une colonne par résumé, dans cet ordre.
    summary_types: list[SummaryType]


class GroupHeading(TypedDict):
    name: str
    measures: list[MeasureHeading]


class PeriodRow(TypedDict):
    name: str
    # Seulement pour une semaine, dont le numéro ne suffit pas à trouver les dates.
    days: str | None
    is_incomplete: bool
    cells: list[str]


def list_chosen_types(choice: SummaryChoice) -> list[SummaryType]:
    chosen: list[SummaryType] = [
        summary_type
        for summary_type in SUMMARY_TYPE_LABELS
        if summary_type in choice["summary_types"]
    ]
    return chosen if choice["weight_id"] is None else [*chosen, "weighted_mean"]


def make_headings(
    groups: Sequence[MeasureGroup],
    measures: Sequence[Measure],
    choices: Mapping[int, SummaryChoice],
) -> list[GroupHeading]:
    """Écarte les mesures sans résumé choisi, et les groupes qui n'ont qu'elles."""
    headings: list[GroupHeading] = [
        {
            "name": group["name"],
            "measures": [
                {
                    "measure_id": measure["id"],
                    "name": measure["name"],
                    "unit": measure["unit"],
                    "decimals": measure["decimals"],
                    "summary_types": summary_types,
                }
                for measure in measures
                if measure["group_id"] == group["id"]
                # Seul un nombre a des décimales et des résumés.
                and measure["decimals"] is not None
                and (summary_types := list_chosen_types(choices[measure["id"]]))
            ],
        }
        for group in groups
    ]
    return [heading for heading in headings if heading["measures"]]


def make_cells(
    headings: Sequence[GroupHeading],
    start_day: date,
    results: Mapping[tuple[date, int], PeriodResults],
) -> list[str]:
    """Rend les cases d'une période, dans l'ordre des colonnes."""
    cells: list[str] = []
    for measure in (measure for group in headings for measure in group["measures"]):
        result = results.get((start_day, measure["measure_id"]))
        cells.extend(
            format_result(
                summary_type, result and result[summary_type], measure["decimals"]
            )
            for summary_type in measure["summary_types"]
        )
    return cells


def make_rows(
    period_type: PeriodType,
    periods: Sequence[date],
    headings: Sequence[GroupHeading],
    results: Mapping[tuple[date, int], PeriodResults],
    today: date,
) -> list[PeriodRow]:
    return [
        {
            "name": format_period(period_type, start_day),
            "days": format_week_days(start_day) if period_type == "week" else None,
            "is_incomplete": is_period_incomplete(period_type, start_day, today),
            "cells": make_cells(headings, start_day, results),
        }
        for start_day in periods
    ]
