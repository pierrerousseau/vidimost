import pytest

from tools.check_docs import (
    Document,
    IndexRow,
    list_index_problems,
    list_plan_problems,
    list_spec_problems,
    list_status_problems,
    parse_document,
    parse_index,
)

INDEX_HEADER = (
    "# Specs\n\n| Spec | A | B | C | Statut | Issue |\n|---|---|---|---|---|---|\n"
)


def make_document(
    folder: str, slug: str, status: str | None, checked: int = 0, unchecked: int = 0
) -> Document:
    return {
        "path": f"docs/{folder}/{slug}.md",
        "slug": slug,
        "status": status,
        "checked": checked,
        "unchecked": unchecked,
    }


def make_row(slug: str | None, status: str) -> IndexRow:
    return {"title": "Titre", "slug": slug, "status": status}


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Statut : validé · Mis à jour le 2026-12-27", "validé"),
        ("- **Statut :** En cours\n- **Mis à jour le :** 2026-12-27", "En cours"),
        ("# Sans état", None),
    ],
)
def test_parse_document_reads_both_status_forms(
    text: str, expected: str | None
) -> None:
    assert parse_document("docs/plans/a.md", text)["status"] == expected


def test_parse_document_counts_only_steps_and_criteria() -> None:
    text = """- [x] **CA-1 :** Quand a, alors b.
- [ ] **CA-2 :** Quand c, alors d.
- [ ] **CA-3 (retiré) :** Quand e, alors f.
- [X] **1. Étape**
- [ ] Une question ouverte ?
"""
    document = parse_document("docs/specs/a.md", text)
    assert (document["checked"], document["unchecked"]) == (2, 1)


def test_parse_index_reads_linked_and_unwritten_specs() -> None:
    text = INDEX_HEADER + (
        "| [Socle](socle.md) | u | | | Validée | #1 |\n"
        "| Import | u | | [Socle](socle.md) | À rédiger | à créer |\n"
    )
    assert [(row["slug"], row["status"]) for row in parse_index(text)] == [
        ("socle", "Validée"),
        (None, "À rédiger"),
    ]


def test_parse_index_rejects_malformed_row() -> None:
    with pytest.raises(ValueError, match="mal formée"):
        _ = list(parse_index(INDEX_HEADER + "| Socle | Validée |\n"))


@pytest.mark.parametrize(
    ("folder", "status", "count"),
    [
        ("adr", "remplacé par [ADR-0007](0007-x.md)", 0),
        ("specs", "Implémentée", 0),
        ("specs", "Contrôlée", 0),
        ("plans", "Contrôlée", 1),
        ("specs", "Terminé", 1),
        ("plans", None, 1),
    ],
)
def test_list_status_problems(folder: str, status: str | None, count: int) -> None:
    documents = [make_document(folder, "a", status)]
    assert len(list(list_status_problems(folder, documents))) == count


@pytest.mark.parametrize(
    ("rows", "expected"),
    [
        ([make_row("a", "Validée")], None),
        ([make_row("a", "Brouillon")], "Brouillon dans l'index"),
        ([make_row("a", "Validée"), make_row("b", "Validée")], "b.md n'existe pas"),
        ([make_row("a", "Validée"), make_row(None, "Validée")], "sans fichier"),
        ([make_row("a", "Validée"), make_row(None, "À rédiger")], None),
        ([], "absente de l'index"),
    ],
)
def test_list_index_problems(rows: list[IndexRow], expected: str | None) -> None:
    specs = {"a": make_document("specs", "a", "Validée")}
    problems = list(list_index_problems(rows, specs))
    if expected is None:
        assert problems == []
    else:
        assert len(problems) == 1
        assert expected in problems[0]


@pytest.mark.parametrize("status", ["Implémentée", "Contrôlée"])
def test_list_spec_problems_flags_unfinished_done_spec(status: str) -> None:
    specs = {
        "a": make_document("specs", "a", status, checked=1, unchecked=2),
        "b": make_document("specs", "b", "Validée", unchecked=3),
    }
    assert list(list_spec_problems(specs, {})) == [
        f"docs/specs/a.md : {status}, mais 2 critère(s) non coché(s)",
        f"docs/specs/a.md : {status}, mais sans plan",
    ]


@pytest.mark.parametrize(
    ("plan", "spec_status", "expected"),
    [
        (make_document("plans", "a", "Terminé", 2), "Implémentée", None),
        (make_document("plans", "a", "Terminé", 2), "Contrôlée", None),
        (make_document("plans", "a", "En cours", 1, 1), "Validée", None),
        (make_document("plans", "a", "À valider", 0, 2), "Validée", None),
        (make_document("plans", "a", "Terminé", 1, 1), "Implémentée", "non cochée"),
        (make_document("plans", "a", "À valider", 1, 1), "Validée", "1 étape(s) coch"),
        (make_document("plans", "a", "Terminé", 2), "Validée", "la spec est Validée"),
        (make_document("plans", "a", "En cours", 1), "Implémentée", "Implémentée"),
        (make_document("plans", "a", "En cours", 1), "Contrôlée", "Contrôlée"),
        (make_document("plans", "a", "En cours"), "Validée", "aucune étape"),
        (make_document("plans", "b", "En cours", 1), "Validée", "ni spec"),
        (make_document("plans", "2026-12-27-b", "Terminé", 1), "Validée", None),
    ],
)
def test_list_plan_problems(
    plan: Document, spec_status: str, expected: str | None
) -> None:
    specs = {"a": make_document("specs", "a", spec_status)}
    problems = list(list_plan_problems({plan["slug"]: plan}, specs))
    if expected is None:
        assert problems == []
    else:
        assert len(problems) == 1
        assert expected in problems[0]
