import pytest

from vidimost.repository import ColorChoice, Measure, SummaryType, Thresholds
from vidimost.shades import make_value_scale
from vidimost.summary_table import (
    MeasureHeading,
    SummaryShading,
    make_change_scales,
    make_summary_cell,
)

MEASURE: Measure = {
    "id": 1,
    "group_id": 1,
    "name": "humeur",
    "value_type": "number",
    "unit": None,
    "decimals": 0,
}
HEADING: MeasureHeading = {
    "measure_id": 1,
    "name": "humeur",
    "unit": None,
    "decimals": 0,
    "summary_types": ["mean", "change"],
}
COLORS: ColorChoice = {"low_color": "red", "middle_color": None, "high_color": "green"}
THRESHOLDS: Thresholds = {
    "low_threshold": None,
    "middle_threshold": 3,
    "high_threshold": None,
}
SHADING: SummaryShading = {
    "colors": {1: COLORS},
    "value_scales": {1: make_value_scale([1, 2, 5], THRESHOLDS)},
    "change_scales": make_change_scales({1: {"lowest": -4, "highest": 1.4}}, [MEASURE]),
}


@pytest.mark.parametrize(
    ("summary_type", "value", "text", "shade"),
    [
        ("mean", 5, "5", "extreme-green shade-20"),
        # Le nombre affiché est celui du milieu : aucun des deux n'est coloré.
        ("mean", 2.6, "3", ""),
        ("mean", 3.4, "3", ""),
        ("min", 1, "1", "extreme-red shade-20"),
        ("max", 4, "4", "extreme-green shade-10"),
        # Hors de l'échelle, avec un poids négatif.
        ("weighted_mean", -12, "-12", "extreme-red shade-20"),
        # La progression a sa propre échelle, elle aussi arrondie.
        ("change", 1.4, "+1", "extreme-green shade-20"),
        ("change", -2, "-2", "extreme-red shade-10"),
        ("change", -0.4, "0", ""),
        ("change", None, "–", ""),
    ],
)
def test_summaries_are_colored_as_shown(
    summary_type: SummaryType, value: float | None, text: str, shade: str
) -> None:
    cell = make_summary_cell(summary_type, value, HEADING, SHADING)
    assert cell == {"text": text, "shade": shade}


def test_measure_without_color_stays_white() -> None:
    shading: SummaryShading = {**SHADING, "value_scales": {}, "change_scales": {}}
    assert make_summary_cell("mean", 5, HEADING, shading)["shade"] == ""
