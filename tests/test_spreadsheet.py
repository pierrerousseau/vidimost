from datetime import date
from decimal import Decimal
from io import BytesIO

import pytest

from tests.ods import make_ods, pack_archive, pack_rows, write_cell
from vidimost.errors import SpreadsheetError
from vidimost.spreadsheet import Cell, Sheet, read_sheets

UNREADABLE = "Le fichier n'est pas un tableur .ods lisible."


def text_cell(text: str) -> Cell:
    return {"text": text, "number": None, "day": None, "is_error": False}


def read_rows(rows: str) -> Sheet:
    return read_sheets(pack_rows({"jours": rows}), ["jours"])["jours"]


def read_paragraphs(content: str) -> str:
    cell = f'<table:table-cell office:value-type="string">{content}</table:table-cell>'
    return read_rows(f"<table:table-row>{cell}</table:table-row>")[1][0]["text"]


def test_read_sheets_keeps_filled_cells_with_their_place_and_type() -> None:
    day = date(2026, 3, 14)
    file = make_ods({"jours": [["a", None, -1.5], [], [day, "#VALUE!"]]})
    assert read_sheets(file, ["jours"]) == {
        "jours": {
            1: {
                0: text_cell("a"),
                2: text_cell("-1.5") | {"number": Decimal("-1.5")},
            },
            3: {
                0: text_cell("2026-03-14") | {"day": day},
                1: text_cell("#VALUE!") | {"is_error": True},
            },
        }
    }


@pytest.mark.parametrize("value_type", ["float", "percentage", "currency"])
def test_number_is_exact_and_not_as_displayed(value_type: str) -> None:
    attributes = f'office:value-type="{value_type}" office:value="12.345"'
    sheet = read_rows(
        f"<table:table-row><table:table-cell {attributes}>"
        + "<text:p>12,3</text:p></table:table-cell></table:table-row>"
    )
    assert sheet[1][0] == text_cell("12,3") | {"number": Decimal("12.345")}


@pytest.mark.parametrize(
    ("written", "expected"),
    [
        ("2026-03-14T10:30:00", date(2026, 3, 14)),
        ("12026-03-14", None),
    ],
)
def test_day_ignores_time_and_unknown_years(
    written: str, expected: date | None
) -> None:
    attributes = f'office:value-type="date" office:date-value="{written}"'
    sheet = read_rows(
        f"<table:table-row><table:table-cell {attributes}/></table:table-row>"
    )
    assert sheet[1][0]["day"] == expected


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        ("<text:p>un</text:p><text:p>deux</text:p>", "un\ndeux"),
        ("<text:p>un<text:line-break/>deux</text:p>", "un\ndeux"),
        (
            '<text:p>un<text:s text:c="2"/>deux<text:tab/>trois</text:p>',
            "un  deux\ttrois",
        ),
        ("<text:p>un <text:span>deux</text:span> trois</text:p>", "un deux trois"),
        (
            "<office:annotation><text:p>note</text:p></office:annotation>"
            + "<text:p>un</text:p>",
            "un",
        ),
    ],
)
def test_text_is_read_as_displayed(content: str, expected: str) -> None:
    assert read_paragraphs(content) == expected


def test_merged_and_repeated_cells_keep_the_next_ones_in_place() -> None:
    sheet = read_rows(
        f"<table:table-row>{write_cell('a')}"
        + '<table:covered-table-cell table:number-columns-repeated="2"/>'
        + '<table:table-cell table:number-columns-repeated="2"'
        + ' office:value-type="string"><text:p>-</text:p></table:table-cell>'
        + "</table:table-row>"
    )
    assert sheet == {1: {0: text_cell("a"), 3: text_cell("-"), 4: text_cell("-")}}


def test_repeated_rows_keep_the_next_ones_in_place() -> None:
    sheet = read_rows(
        '<table:table-row table:number-rows-repeated="1048573"><table:table-cell/>'
        + '</table:table-row><table:table-row table:number-rows-repeated="2">'
        + f"{write_cell('a')}</table:table-row>"
    )
    assert sheet == {1048574: {0: text_cell("a")}, 1048575: {0: text_cell("a")}}


def test_other_sheets_are_ignored() -> None:
    file = make_ods({"jours": [["a"]], "potager": [["b"]]})
    assert list(read_sheets(file, ["jours"])) == ["jours"]


def test_missing_sheet_is_named() -> None:
    with pytest.raises(SpreadsheetError, match="^L'onglet « mois » manque"):
        _ = read_sheets(make_ods({"jours": []}), ["jours", "mois"])


@pytest.mark.parametrize(
    "file",
    [
        BytesIO(),
        BytesIO(b"date;pas\n2026-03-14;7500\n"),
        pack_archive("<workbook/>", "xl/workbook.xml"),
        pack_archive("contenu abîmé"),
        # Archive coupée en plein milieu, comme après une copie interrompue.
        BytesIO(make_ods({"jours": [["a"]]}).getvalue()[:200]),
    ],
)
def test_unreadable_file_is_refused(file: BytesIO) -> None:
    with pytest.raises(SpreadsheetError) as raised:
        _ = read_sheets(file, ["jours"])
    assert str(raised.value) == UNREADABLE


def test_malformed_number_is_refused() -> None:
    cell = '<table:table-cell office:value-type="float" office:value="douze"/>'
    with pytest.raises(SpreadsheetError, match=UNREADABLE):
        _ = read_rows(f"<table:table-row>{cell}</table:table-row>")
