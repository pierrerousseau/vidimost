from collections.abc import Sequence
from datetime import date

import pytest

from tests.ods import Value, make_ods
from vidimost.errors import SpreadsheetError
from vidimost.history import (
    DayHistory,
    PeriodHistory,
    format_column,
    parse_days,
    parse_history,
    parse_periods,
)
from vidimost.repository import PeriodType
from vidimost.spreadsheet import read_sheets

TODAY = date(2026, 3, 15)
DAY = date(2026, 3, 14)
GROUPS = [None, "météo", None, "sport", "commentaire"]
NAMES = ["jour", "température", "ciel", "pas"]


def parse_rows(
    *rows: Sequence[Value],
    groups: Sequence[Value] = GROUPS,
    names: Sequence[Value] = NAMES,
) -> DayHistory:
    file = make_ods({"jours": [groups, names, *rows]})
    return parse_days(read_sheets(file, ["jours"])["jours"], TODAY)


def parse_column(*values: Value) -> DayHistory:
    """Une seule mesure, « sport / pas », avec une valeur par jour de mars."""
    rows = ([date(2026, 3, day), value] for day, value in enumerate(values, start=1))
    return parse_rows(
        *rows, groups=[None, "sport", "commentaire"], names=["jour", "pas"]
    )


def test_measures_follow_the_sheet_with_their_values_and_comments() -> None:
    history = parse_rows(
        [date(2026, 3, 13), -1.5, "gris", 0, "jour de marche"],
        [DAY, 12, "-", None, "-"],
    )
    assert history == {
        "measures": [
            {
                "group_name": "météo",
                "name": "température",
                "value_type": "number",
                "decimals": 1,
                "values": [(date(2026, 3, 13), -1.5), (DAY, 12.0)],
            },
            {
                "group_name": "météo",
                "name": "ciel",
                "value_type": "text",
                "decimals": None,
                "values": [(date(2026, 3, 13), "gris")],
            },
            {
                "group_name": "sport",
                "name": "pas",
                "value_type": "number",
                "decimals": 0,
                "values": [(date(2026, 3, 13), 0.0)],
            },
        ],
        "comments": [(date(2026, 3, 13), ["jour de marche"])],
        "rejections": [],
    }


def test_one_number_is_enough_to_make_a_number_measure() -> None:
    history = parse_column("12;5", 3)
    assert history["measures"][0]["value_type"] == "number"
    assert history["measures"][0]["values"] == [(date(2026, 3, 2), 3.0)]
    assert [rejection["content"] for rejection in history["rejections"]] == ["12;5"]


def test_number_typed_as_text_is_read_as_on_the_day_page() -> None:
    values = parse_column(3, "12,5")["measures"][0]["values"]
    assert [value for _, value in values] == [3.0, 12.5]


@pytest.mark.parametrize(
    ("values", "expected"),
    [([1, 2.0], 0), ([1, 2.25, 3.5], 2), ([0.123456789012], 10)],
)
def test_decimals_are_the_most_precise_of_the_column(
    values: Sequence[Value], expected: int
) -> None:
    assert parse_column(*values)["measures"][0]["decimals"] == expected


def test_column_without_value_creates_no_measure() -> None:
    history = parse_column("-", None, "#VALUE!")
    assert history["measures"] == []
    assert [rejection["column"] for rejection in history["rejections"]] == [
        "sport / pas"
    ]


@pytest.mark.parametrize(
    ("value", "reason"),
    [
        ("12;5", "« pas » attend un nombre, comme 12,5 ou -3, et non « 12;5 »."),
        (DAY, "« pas » attend un nombre, comme 12,5 ou -3, et non « 2026-03-14 »."),
        (1234567890123456, "« pas » dépasse 15 chiffres."),
        # Un grand nombre rond se tape aussi avec tous ses chiffres.
        (10**20, "« pas » dépasse 15 chiffres."),
        ("#VALUE!", "La case contient une erreur de calcul du tableur."),
    ],
)
def test_unusable_value_is_listed(value: Value, reason: str) -> None:
    assert parse_column(1, value)["rejections"] == [
        {
            "moment": "2026-03-02",
            "column": "sport / pas",
            "content": str(value),
            "reason": reason,
        }
    ]


@pytest.mark.parametrize(
    ("moment", "expected_moment", "reason"),
    [
        (None, "ligne 3", "La ligne n'a pas de date."),
        ("-", "ligne 3", "La ligne n'a pas de date."),
        ("14 mars", "14 mars", "La date de la ligne est illisible."),
        (
            date(2026, 3, 16),
            "2026-03-16",
            "Cette journée n'a pas encore commencé.",
        ),
    ],
)
def test_values_and_comment_of_an_unusable_day_are_listed(
    moment: Value, expected_moment: str, reason: str
) -> None:
    history = parse_rows([moment, None, None, 7500, "jour de marche"])
    assert history["comments"] == []
    assert history["rejections"] == [
        {
            "moment": expected_moment,
            "column": column,
            "content": content,
            "reason": reason,
        }
        for column, content in [
            ("sport / pas", "7500"),
            ("jours / commentaire", "jour de marche"),
        ]
    ]


def test_unusable_day_without_content_is_not_listed() -> None:
    assert parse_rows([date(2026, 3, 16), "-"], ["14 mars"])["rejections"] == []


def test_error_in_a_comment_is_listed() -> None:
    history = parse_rows([DAY, None, None, None, "#VALUE!"])
    assert history["comments"] == []
    assert history["rejections"][0]["column"] == "jours / commentaire"


def test_value_without_column_name_is_listed() -> None:
    history = parse_rows([DAY, None, None, None, None, None, 5])
    assert history["rejections"] == [
        {
            "moment": "2026-03-14",
            "column": "colonne G",
            "content": "5",
            "reason": "La colonne n'a pas de nom.",
        }
    ]


@pytest.mark.parametrize(
    ("index", "expected"),
    [(0, "colonne A"), (25, "colonne Z"), (26, "colonne AA"), (701, "colonne ZZ")],
)
def test_column_without_name_is_named_as_in_the_sheet(
    index: int, expected: str
) -> None:
    assert format_column(index, None) == expected


def test_same_name_is_accepted_in_two_groups() -> None:
    history = parse_rows(
        [DAY, 1, 2],
        groups=[None, "échecs", "course", "commentaire"],
        names=["jour", "score", "score"],
    )
    assert [measure["group_name"] for measure in history["measures"]] == [
        "échecs",
        "course",
    ]


@pytest.mark.parametrize(
    ("text", "comments"),
    [
        ("Lyon, genou", [(DAY, ["Lyon", "genou"])]),
        (" Lyon ,, genou\npluie,Lyon", [(DAY, ["Lyon", "genou", "pluie"])]),
        (" , ,", []),
    ],
)
def test_day_comment_is_split(
    text: str, comments: list[tuple[date, list[str]]]
) -> None:
    history = parse_rows([DAY, None, None, 1, text])
    assert (history["comments"], history["rejections"]) == (comments, [])


def test_comment_column_can_be_named_with_the_measures() -> None:
    history = parse_rows(
        [DAY, 1, "jour de marche"],
        groups=[None, "sport"],
        names=["jour", "pas", "commentaire"],
    )
    assert history["comments"] == [(DAY, ["jour de marche"])]
    assert [measure["name"] for measure in history["measures"]] == ["pas"]


@pytest.mark.parametrize(
    ("groups", "names", "message"),
    [
        (
            [None, "sport"],
            ["jour", "pas"],
            "La colonne « commentaire » manque dans l'onglet « jours ».",
        ),
        (
            [None, None, "sport", "commentaire"],
            ["jour", "pas", "vélo"],
            "La mesure « pas » n'a pas de groupe.",
        ),
        (
            [None, "sport", None, "commentaire"],
            ["jour", "pas", "pas"],
            "Deux colonnes du groupe « sport » ont le même nom : « pas ».",
        ),
        (
            [None, "s" * 51, "commentaire"],
            ["jour", "pas"],
            f"Le nom du groupe « {'s' * 51} » dépasse 50 caractères.",
        ),
        (
            [None, "sport", "commentaire"],
            ["jour", "p" * 51],
            f"Le nom de la mesure « {'p' * 51} » dépasse 50 caractères.",
        ),
    ],
)
def test_ambiguous_header_is_refused(
    groups: Sequence[Value], names: Sequence[Value], message: str
) -> None:
    with pytest.raises(SpreadsheetError) as raised:
        _ = parse_rows(groups=groups, names=names)
    assert str(raised.value) == message


def parse_period_rows(sheet_name: str, *rows: Sequence[Value]) -> PeriodHistory:
    header = [[None, "sport", "commentaire"], ["période", "pas"]]
    sheets = read_sheets(make_ods({sheet_name: [*header, *rows]}), [sheet_name])
    return parse_periods(sheets[sheet_name], sheet_name)


@pytest.mark.parametrize(
    ("sheet_name", "period_type", "period", "start_day"),
    [
        # Le premier lundi de 2024 est le 1er janvier : l'année en compte 53.
        ("semaines", "week", "2024//01", date(2024, 1, 1)),
        ("semaines", "week", "2024//53", date(2024, 12, 30)),
        ("semaines", "week", "2025//01", date(2025, 1, 6)),
        ("semaines", "week", "2025//52", date(2025, 12, 29)),
        ("semaines", "week", "2026//01", date(2026, 1, 5)),
        ("mois", "month", "2025//03", date(2025, 3, 1)),
        ("mois", "month", "2025//12", date(2025, 12, 1)),
    ],
)
def test_comment_goes_to_the_period_of_the_sheet(
    sheet_name: str, period_type: PeriodType, period: str, start_day: date
) -> None:
    assert parse_period_rows(sheet_name, [period, 7500, " vacances "]) == {
        "comments": [
            {"period_type": period_type, "start_day": start_day, "comment": "vacances"}
        ],
        "rejections": [],
    }


def test_period_without_comment_and_summaries_are_ignored() -> None:
    history = parse_period_rows(
        "mois", ["2025//03", "#DIV/0!"], ["2025//04", 3, "-"], ["2025//13", 3]
    )
    assert history == {"comments": [], "rejections": []}


@pytest.mark.parametrize(
    ("sheet_name", "period", "expected_moment", "reason"),
    [
        ("semaines", "2025//53", "2025//53", "Cette période n'existe pas."),
        ("semaines", "2025//00", "2025//00", "Cette période n'existe pas."),
        ("semaines", "9999//99", "9999//99", "Cette période n'existe pas."),
        ("mois", "2025//13", "2025//13", "Cette période n'existe pas."),
        ("mois", "0000//01", "0000//01", "Cette période n'existe pas."),
        ("mois", "mars 2025", "mars 2025", "La période de la ligne est illisible."),
        ("mois", None, "ligne 3", "La ligne n'a pas de période."),
    ],
)
def test_comment_of_an_unusable_period_is_listed(
    sheet_name: str, period: Value, expected_moment: str, reason: str
) -> None:
    assert parse_period_rows(sheet_name, [period, None, "vacances"]) == {
        "comments": [],
        "rejections": [
            {
                "moment": expected_moment,
                "column": f"{sheet_name} / commentaire",
                "content": "vacances",
                "reason": reason,
            }
        ],
    }


def test_error_in_a_period_comment_is_listed() -> None:
    history = parse_period_rows("mois", ["2025//03", None, "#VALUE!"])
    assert history["comments"] == []
    assert history["rejections"][0]["reason"] == (
        "La case contient une erreur de calcul du tableur."
    )


def test_period_sheet_needs_its_comment_column() -> None:
    sheets = read_sheets(make_ods({"mois": [[None, "sport"]]}), ["mois"])
    with pytest.raises(SpreadsheetError, match="manque dans l'onglet « mois »"):
        _ = parse_periods(sheets["mois"], "mois")


def test_history_gathers_the_three_sheets() -> None:
    header = [[None, "sport", "commentaire"], ["période", "pas"]]
    file = make_ods(
        {
            "jours": [*header, [DAY, 7500, "jour de marche"], [DAY, "a"]],
            "semaines": [*header, ["2026//10", None, "vacances"]],
            "mois": [*header, ["2026//03", None, "mer"], ["2026//13", None, "ski"]],
        }
    )
    history = parse_history(read_sheets(file, ["jours", "semaines", "mois"]), TODAY)
    assert [measure["name"] for measure in history["measures"]] == ["pas"]
    assert history["day_comments"] == [(DAY, ["jour de marche"])]
    assert [comment["comment"] for comment in history["period_comments"]] == [
        "vacances",
        "mer",
    ]
    assert [rejection["column"] for rejection in history["rejections"]] == [
        "sport / pas",
        "mois / commentaire",
    ]
