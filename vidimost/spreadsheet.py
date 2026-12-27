"""Lecture d'un tableur au format OpenDocument (`.ods`)."""

import zlib
from collections.abc import Collection, Iterable
from datetime import date
from decimal import Decimal
from typing import IO, TypedDict
from xml.etree import ElementTree
from xml.etree.ElementTree import Element
from zipfile import BadZipFile, ZipFile

from vidimost.errors import SpreadsheetError

# Fichier de l'archive qui contient les onglets.
CONTENT_NAME = "content.xml"
# Espaces de noms XML du format, tels que Python les place devant chaque nom.
OFFICE = "{urn:oasis:names:tc:opendocument:xmlns:office:1.0}"
TABLE = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"
TEXT = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
# Ajout de LibreOffice : lui seul distingue une erreur de formule d'un texte.
CALC_EXTENSION = (
    "{urn:org:documentfoundation:names:experimental:calc:xmlns:calcext:1.0}"
)
# Une case recouverte par une fusion occupe aussi une colonne.
CELL_TAGS = {f"{TABLE}table-cell", f"{TABLE}covered-table-cell"}
NUMBER_TYPES = {"float", "percentage", "currency"}


class Cell(TypedDict):
    # Contenu tel qu'il est affiché dans le tableur.
    text: str
    # Nombre exact, que l'affichage peut arrondir.
    number: Decimal | None
    day: date | None
    is_error: bool


# Cases remplies d'une ligne, par numéro de colonne à partir de 0.
type Row = dict[int, Cell]
# Lignes remplies d'un onglet, par numéro affiché dans le tableur, à partir de 1.
type Sheet = dict[int, Row]


def read_text(element: Element) -> str:
    """Le format remplace les espaces répétés et les tabulations par des éléments."""
    if element.tag == f"{TEXT}s":
        return " " * int(element.get(f"{TEXT}c", "1"))
    if element.tag == f"{TEXT}tab":
        return "\t"
    if element.tag == f"{TEXT}line-break":
        return "\n"
    children = (read_text(child) + (child.tail or "") for child in element)
    return (element.text or "") + "".join(children)


def parse_cell_day(text: str) -> date | None:
    """Rend `None` pour une date que Python ne sait pas représenter."""
    try:
        # L'heure éventuelle ne compte pas.
        return date.fromisoformat(text.partition("T")[0])
    except ValueError:
        return None


def read_cell(element: Element) -> Cell | None:
    """Rend `None` pour une case vide, même si elle a une mise en forme."""
    value_type = element.get(f"{OFFICE}value-type")
    if value_type is None:
        return None
    return {
        # Les paragraphes directs seulement : une note de la case a aussi les siens.
        "text": "\n".join(map(read_text, element.findall(f"{TEXT}p"))),
        "number": Decimal(element.get(f"{OFFICE}value", ""))
        if value_type in NUMBER_TYPES
        else None,
        "day": parse_cell_day(element.get(f"{OFFICE}date-value", ""))
        if value_type == "date"
        else None,
        "is_error": element.get(f"{CALC_EXTENSION}value-type") == "error",
    }


def read_row(element: Element) -> Row:
    row: Row = {}
    column = 0
    for child in element:
        if child.tag not in CELL_TAGS:
            continue
        next_column = column + int(child.get(f"{TABLE}number-columns-repeated", "1"))
        cell = read_cell(child)
        if cell is not None:
            row |= dict.fromkeys(range(column, next_column), cell)
        column = next_column
    return row


def read_sheet(elements: Iterable[Element]) -> Sheet:
    sheet: Sheet = {}
    line = 1
    for element in elements:
        next_line = line + int(element.get(f"{TABLE}number-rows-repeated", "1"))
        row = read_row(element)
        # Un onglet finit par un million de lignes vides, notées en une seule fois.
        if row:
            sheet |= dict.fromkeys(range(line, next_line), row)
        line = next_line
    return sheet


def read_content(file: IO[bytes]) -> Element:
    with ZipFile(file) as archive, archive.open(CONTENT_NAME) as content:
        return ElementTree.parse(content).getroot()


def read_sheets(file: IO[bytes], names: Collection[str]) -> dict[str, Sheet]:
    """Lit seulement les onglets demandés, qui doivent tous exister."""
    try:
        tables = {
            table.get(f"{TABLE}name"): table
            for table in read_content(file).iter(f"{TABLE}table")
        }
        sheets = {
            name: read_sheet(tables[name].iter(f"{TABLE}table-row"))
            for name in names
            if name in tables
        }
    # Archive abîmée, sans contenu ou chiffrée, puis XML ou valeur mal formés.
    except (
        *(BadZipFile, EOFError, KeyError, RuntimeError, zlib.error),
        *(ElementTree.ParseError, ArithmeticError, ValueError),
    ) as error:
        raise SpreadsheetError(
            "Le fichier n'est pas un tableur .ods lisible."
        ) from error
    for name in names:
        if name not in sheets:
            raise SpreadsheetError(f"L'onglet « {name} » manque dans le tableur.")
    return sheets
