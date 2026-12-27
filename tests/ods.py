"""Fabrique de tableurs fictifs, car le vrai ne doit jamais être versionné."""

from collections.abc import Mapping, Sequence
from datetime import date
from io import BytesIO
from xml.sax.saxutils import escape
from zipfile import ZipFile

# Une case : `None` est vide, et un texte qui commence par « # » est une erreur.
type Value = str | int | float | date | None

NAMESPACES = {
    "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
    "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
    "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
    "calcext": "urn:org:documentfoundation:names:experimental:calc:xmlns:calcext:1.0",
}


def pack_archive(content: str, name: str = "content.xml") -> BytesIO:
    file = BytesIO()
    with ZipFile(file, "w") as archive:
        archive.writestr(name, content)
    _ = file.seek(0)
    return file


def pack_rows(sheets: Mapping[str, str]) -> BytesIO:
    """Reçoit les lignes déjà écrites en XML, pour les cas particuliers du format."""
    declarations = " ".join(f'xmlns:{key}="{uri}"' for key, uri in NAMESPACES.items())
    tables = "".join(
        f'<table:table table:name="{name}">{rows}</table:table>'
        for name, rows in sheets.items()
    )
    return pack_archive(f"<office:content {declarations}>{tables}</office:content>")


def write_cell(value: Value) -> str:
    if value is None:
        return "<table:table-cell/>"
    if isinstance(value, date):
        attributes = f'office:value-type="date" office:date-value="{value}"'
    elif not isinstance(value, str):
        attributes = f'office:value-type="float" office:value="{value}"'
    elif value.startswith("#"):
        attributes = 'office:value-type="string" calcext:value-type="error"'
    else:
        attributes = 'office:value-type="string"'
    text = f"<text:p>{escape(str(value))}</text:p>"
    return f"<table:table-cell {attributes}>{text}</table:table-cell>"


def make_ods(sheets: Mapping[str, Sequence[Sequence[Value]]]) -> BytesIO:
    return pack_rows(
        {
            name: "".join(
                f"<table:table-row>{''.join(map(write_cell, row))}</table:table-row>"
                for row in rows
            )
            for name, rows in sheets.items()
        }
    )
