import pytest

from vidimost.forms import (
    check_measure,
    check_name,
    parse_measure,
    read_measure_input,
)

# Saisie acceptée, à modifier champ par champ.
VALID = {
    "group_id": "1",
    "name": "pas",
    "value_type": "number",
    "unit": "",
    "decimals": "1",
}


@pytest.mark.parametrize("name", ["a", "é" * 50, "Température (matin)"])
def test_check_name_accepts_up_to_50_characters(name: str) -> None:
    assert check_name("Le nom", name) is None


@pytest.mark.parametrize(
    ("name", "message"),
    [("", "Le nom est vide."), ("é" * 51, "Le nom dépasse 50 caractères.")],
)
def test_check_name_explains_refusal(name: str, message: str) -> None:
    assert check_name("Le nom", name) == message


@pytest.mark.parametrize(
    "changes",
    [
        {},
        {"unit": "é" * 10, "decimals": "0"},
        {"unit": "  km  ", "decimals": " 10 "},
        {"value_type": "text", "unit": "x" * 11, "decimals": "beaucoup"},
    ],
)
def test_check_measure_accepts(changes: dict[str, str]) -> None:
    assert check_measure(read_measure_input(VALID | changes), [1, 2]) == {}


@pytest.mark.parametrize(
    ("changes", "errors"),
    [
        ({"group_id": "3"}, {"group_id": "Le groupe choisi n'existe pas."}),
        ({"group_id": "sport"}, {"group_id": "Le groupe choisi n'existe pas."}),
        ({"name": "  "}, {"name": "Le nom de la mesure est vide."}),
        ({"name": "x" * 51}, {"name": "Le nom de la mesure dépasse 50 caractères."}),
        (
            {"value_type": "date"},
            {"value_type": "Le type doit être « nombre » ou « texte »."},
        ),
        ({"unit": "x" * 11}, {"unit": "L'unité dépasse 10 caractères."}),
    ],
)
def test_check_measure_explains_refusal(
    changes: dict[str, str], errors: dict[str, str]
) -> None:
    assert check_measure(read_measure_input(VALID | changes), [1, 2]) == errors


@pytest.mark.parametrize("decimals", ["", "-1", "11", "1,5", "1.0", "un", "9" * 5000])
def test_check_measure_refuses_decimals(decimals: str) -> None:
    values = read_measure_input(VALID | {"decimals": decimals})
    assert check_measure(values, [1]) == {
        "decimals": "Le nombre de décimales doit être un entier de 0 à 10."
    }


def test_check_measure_reports_every_refused_field() -> None:
    assert set(check_measure(read_measure_input({}), [1])) == {
        "group_id",
        "name",
        "value_type",
    }


def test_parse_measure_trims_number_settings() -> None:
    changes = {"name": " pas ", "unit": "  ", "decimals": " 0 "}
    assert parse_measure(read_measure_input(VALID | changes)) == {
        "group_id": 1,
        "name": "pas",
        "value_type": "number",
        "unit": None,
        "decimals": 0,
    }


def test_parse_measure_drops_number_settings_of_text() -> None:
    changes = {"value_type": "text", "unit": "km", "decimals": "2"}
    measure = parse_measure(read_measure_input(VALID | changes))
    assert (measure["unit"], measure["decimals"]) == (None, None)
