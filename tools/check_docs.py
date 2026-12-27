"""Vérifie que les états des specs, des plans et des autres documents se tiennent.

Les skills changent ces états à la main, à plusieurs endroits : un oubli ferait
reprendre un travail déjà fini, ou croire fini un travail qui ne l'est pas.
"""

import re
import sys
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import TypedDict

# Fichier d'index des specs, absent de la liste des specs.
INDEX_NAME = "README.md"
# États permis dans chaque dossier de docs/.
STATUS_PATTERNS = {
    "adr": r"proposé|accepté|rejeté|obsolète|remplacé par .*ADR-\d{4}.*",
    "datamodel": r"brouillon|validé",
    "plans": r"À valider|En cours|Terminé",
    "prd": r"brouillon|validé",
    "specs": r"Brouillon|Validée|Implémentée|Contrôlée",
}
# États d'une spec dont le travail est fini, relu ou non par la skill check.
DONE_SPEC_STATUSES = frozenset({"Implémentée", "Contrôlée"})
# Ligne d'état, sous ses deux formes : « Statut : … · date » et « - **Statut :** … ».
STATUS_LINE = re.compile(r"^(?:- \*\*)?Statut :(?:\*\*)? (?P<status>[^·\n]+)", re.M)
# Étape de plan ou critère d'acceptation, coché ou non.
CHECKBOX = re.compile(r"^- \[(?P<mark>[ xX])\] \*\*(?:CA-)?\d+(?P<rest>.*)$", re.M)
# Titre d'une spec dans l'index, quand il pointe vers un fichier.
INDEX_LINK = re.compile(r"\[.*\]\((?P<slug>[^)]+)\.md\)")
# Nom du plan d'un petit changement, qui n'a pas de spec.
DATED_SLUG = re.compile(r"\d{4}-\d{2}-\d{2}-.+")
# Position de l'état et nombre de colonnes dans le tableau de l'index.
INDEX_STATUS_COLUMN = 4
INDEX_COLUMN_COUNT = 6


class Document(TypedDict):
    path: str
    slug: str
    status: str | None
    checked: int
    unchecked: int


class IndexRow(TypedDict):
    title: str
    slug: str | None
    status: str


def parse_document(path: str, text: str) -> Document:
    status = STATUS_LINE.search(text)
    marks = [
        match["mark"] != " "
        for match in CHECKBOX.finditer(text)
        if "retiré" not in match["rest"].lower()
    ]
    return {
        "path": path,
        "slug": Path(path).stem,
        "status": status["status"].strip() if status else None,
        "checked": marks.count(True),
        "unchecked": marks.count(False),
    }


def parse_index(text: str) -> Iterator[IndexRow]:
    table = [line for line in text.splitlines() if line.startswith("|")]
    # Les deux premières lignes sont l'en-tête et son séparateur.
    for line in table[2:]:
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != INDEX_COLUMN_COUNT:
            raise ValueError(f"ligne d'index mal formée : {line}")
        link = INDEX_LINK.fullmatch(cells[0])
        yield {
            "title": cells[0],
            "slug": link["slug"] if link else None,
            "status": cells[INDEX_STATUS_COLUMN],
        }


def list_status_problems(folder: str, documents: Sequence[Document]) -> Iterator[str]:
    for document in documents:
        status = document["status"]
        if status is None:
            yield f"{document['path']} : aucun état"
        elif not re.fullmatch(STATUS_PATTERNS[folder], status):
            yield f"{document['path']} : état inconnu « {status} »"


def list_index_problems(
    rows: Sequence[IndexRow], specs: Mapping[str, Document]
) -> Iterator[str]:
    for row in rows:
        if row["slug"] is None:
            if row["status"] != "À rédiger":
                yield f"index : « {row['title']} » est {row['status']} sans fichier"
        elif row["slug"] not in specs:
            yield f"index : {row['slug']}.md n'existe pas"
        elif row["status"] != specs[row["slug"]]["status"]:
            yield (
                f"{specs[row['slug']]['path']} : {specs[row['slug']]['status']}, "
                f"mais {row['status']} dans l'index"
            )
    indexed = {row["slug"] for row in rows}
    for slug, spec in specs.items():
        if slug not in indexed:
            yield f"{spec['path']} : absente de l'index"


def list_spec_problems(
    specs: Mapping[str, Document], plans: Mapping[str, Document]
) -> Iterator[str]:
    for slug, spec in specs.items():
        if spec["status"] not in DONE_SPEC_STATUSES:
            continue
        if spec["unchecked"]:
            yield (
                f"{spec['path']} : {spec['status']}, "
                f"mais {spec['unchecked']} critère(s) non coché(s)"
            )
        if slug not in plans:
            yield f"{spec['path']} : {spec['status']}, mais sans plan"


def list_plan_problems(
    plans: Mapping[str, Document], specs: Mapping[str, Document]
) -> Iterator[str]:
    for slug, plan in plans.items():
        path, status = plan["path"], plan["status"]
        if not plan["checked"] + plan["unchecked"]:
            yield f"{path} : aucune étape"
        if status == "Terminé" and plan["unchecked"]:
            yield f"{path} : Terminé, mais {plan['unchecked']} étape(s) non cochée(s)"
        if status == "À valider" and plan["checked"]:
            yield f"{path} : À valider, mais {plan['checked']} étape(s) cochée(s)"
        if slug in specs:
            is_done = status == "Terminé"
            if is_done != (specs[slug]["status"] in DONE_SPEC_STATUSES):
                yield f"{path} : {status}, mais la spec est {specs[slug]['status']}"
        elif not DATED_SLUG.fullmatch(slug):
            yield f"{path} : ni spec du même nom, ni date dans le nom"


def read_documents(docs: Path, folder: str) -> list[Document]:
    return [
        parse_document(str(path.relative_to(docs.parent)), path.read_text("utf-8"))
        for path in sorted((docs / folder).glob("*.md"))
        if path.name != INDEX_NAME
    ]


def read_index(docs: Path) -> list[IndexRow]:
    path = docs / "specs" / INDEX_NAME
    return list(parse_index(path.read_text("utf-8"))) if path.exists() else []


def list_problems(docs: Path) -> Iterator[str]:
    documents = {folder: read_documents(docs, folder) for folder in STATUS_PATTERNS}
    for folder, content in documents.items():
        yield from list_status_problems(folder, content)
    specs = {spec["slug"]: spec for spec in documents["specs"]}
    plans = {plan["slug"]: plan for plan in documents["plans"]}
    yield from list_index_problems(read_index(docs), specs)
    yield from list_spec_problems(specs, plans)
    yield from list_plan_problems(plans, specs)


def main() -> int:
    docs = Path(__file__).resolve().parent.parent / "docs"
    if not docs.is_dir():
        print(f"Dossier introuvable : {docs}", file=sys.stderr)
        return 1
    problems = list(list_problems(docs))
    for problem in problems:
        print(problem, file=sys.stderr)
    if not problems:
        print("États des documents cohérents.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
