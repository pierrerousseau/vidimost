from datetime import date

import pytest

from vidimost.forms import (
    check_color_inputs,
    check_date_range,
    check_day,
    check_day_input,
    check_measure,
    check_name,
    check_summary_inputs,
    parse_color_inputs,
    parse_day,
    parse_day_input,
    parse_measure,
    parse_summary_inputs,
    parse_threshold_inputs,
    read_color_inputs,
    read_day_input,
    read_measure_input,
    read_summary_inputs,
)
from vidimost.repository import Measure, ValueType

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


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("2026-03-14", date(2026, 3, 14)),
        ("2024-02-29", date(2024, 2, 29)),
        ("2026-02-30", None),
        ("20260314", None),
        ("2026-W11-6", None),
        ("hier", None),
        ("", None),
    ],
)
def test_parse_day(text: str, expected: date | None) -> None:
    assert parse_day(text) == expected


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("2026-03-13", None),
        ("2026-03-14", None),
        ("2026-03-15", "Cette journée n'a pas encore commencé"),
        ("2026-02-30", "La date « 2026-02-30 » n'existe pas."),
    ],
)
def test_check_day(text: str, message: str | None) -> None:
    error = check_day(text, parse_day(text), date(2026, 3, 14))
    if message is None:
        assert error is None
    else:
        assert error is not None
        assert message in error


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        ("2026-03-13", "2026-03-14", {}),
        ("2026-03-14", "2026-03-14", {}),
        ("0999-12-31", "2026-03-14", {}),
        (
            "2026-03-15",
            "2026-03-14",
            {"start": "La date de début est après la date de fin."},
        ),
        (
            "2026-02-30",
            "",
            {
                "start": "La date « 2026-02-30 » n'existe pas.",
                "end": "La date de fin est vide.",
            },
        ),
    ],
)
def test_check_date_range(start: str, end: str, expected: dict[str, str]) -> None:
    assert check_date_range(start, end) == expected


def make_measure(id: int, name: str, value_type: ValueType) -> Measure:
    return {
        "id": id,
        "group_id": 1,
        "name": name,
        "value_type": value_type,
        "unit": None,
        "decimals": 1 if value_type == "number" else None,
    }


MEASURES = [make_measure(1, "température", "number"), make_measure(2, "ciel", "text")]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("12,5", 12.5),
        ("12.5", 12.5),
        ("-3", -3.0),
        ("0", 0.0),
        (" 007 ", 7.0),
        ("0,00000000000001", 1e-14),
        ("-99999999999999,9", -99999999999999.9),
        ("", None),
        ("   ", None),
    ],
)
def test_number_is_accepted(text: str, expected: float | None) -> None:
    day_input = read_day_input({"measure-1": text}, MEASURES)
    assert check_day_input(day_input, MEASURES) == {}
    assert parse_day_input(day_input, MEASURES)["values"] == {1: expected}


def test_minus_zero_becomes_zero() -> None:
    day_input = read_day_input({"measure-1": "-0"}, MEASURES)
    assert str(parse_day_input(day_input, MEASURES)["values"][1]) == "0.0"


@pytest.mark.parametrize(
    "text",
    [
        *("12;5", "1 200", "abc", "1e5", "1_000", "nan", "inf", "+3", "--3", "-"),
        *("1,2,3", "12,", ",5", "٣"),
    ],
)
def test_badly_written_number_is_refused(text: str) -> None:
    day_input = read_day_input({"measure-1": text}, MEASURES)
    assert check_day_input(day_input, MEASURES) == {
        1: f"« température » attend un nombre, comme 12,5 ou -3, et non « {text} »."
    }


def test_number_with_more_than_15_digits_is_refused() -> None:
    day_input = read_day_input({"measure-1": "-1234567890,123456"}, MEASURES)
    assert check_day_input(day_input, MEASURES) == {
        1: "« température » dépasse 15 chiffres."
    }


def test_texts_are_trimmed_and_blank_ones_are_absent() -> None:
    fields = {"measure-2": " 12;5 ", "comment": "  un\r\ndeux \r\n"}
    day_input = read_day_input(fields, MEASURES)
    assert check_day_input(day_input, MEASURES) == {}
    assert parse_day_input(day_input, MEASURES) == {
        "values": {2: "12;5"},
        "comment": "un\ndeux",
    }
    blank = read_day_input({"measure-2": " ", "comment": "\r\n"}, MEASURES)
    assert parse_day_input(blank, MEASURES) == {"values": {2: None}, "comment": None}


def test_read_day_input_ignores_unknown_measures() -> None:
    fields = {"measure-1": "1", "measure-99": "2", "autre": "3"}
    assert read_day_input(fields, MEASURES) == {"values": {1: "1"}, "comment": ""}


def test_summary_inputs_become_choices() -> None:
    measures = [*MEASURES, make_measure(3, "pluie", "number")]
    fields = {"mean-1": "on", "change-1": "on", "weight-1": "3", "weight-3": ""}
    inputs = read_summary_inputs(fields, measures)
    assert check_summary_inputs(inputs, measures, {1: "météo", 3: "météo"}) == {}
    assert parse_summary_inputs(inputs) == {
        1: {"summary_types": {"mean", "change"}, "weight_id": 3},
        3: {"summary_types": set(), "weight_id": None},
    }


def test_read_summary_inputs_ignores_measures_absent_from_the_form() -> None:
    fields = {"weight-1": "", "weight-9": "", "mean-2": "on"}
    assert list(read_summary_inputs(fields, MEASURES)) == [1]


@pytest.mark.parametrize(
    ("weight_id", "message"),
    [
        ("9", " : la mesure choisie comme poids n'existe pas."),
        ("x", " : la mesure choisie comme poids n'existe pas."),
        ("1", " ne peut pas être son propre poids."),
        ("2", " : la mesure choisie comme poids est de type texte."),
    ],
)
def test_check_summary_inputs_explains_refusal(weight_id: str, message: str) -> None:
    inputs = read_summary_inputs({"weight-1": weight_id}, MEASURES)
    labels = {1: "météo – température", 2: "météo – ciel"}
    errors = check_summary_inputs(inputs, MEASURES, labels)
    assert errors == {1: f"« météo – température »{message}"}


COLOR_FIELDS = {
    **{"low_color-1": "", "middle_color-1": "", "high_color-1": ""},
    **{"low_threshold-1": "", "middle_threshold-1": "", "high_threshold-1": ""},
}


def test_color_inputs_become_choices() -> None:
    fields = COLOR_FIELDS | {"low_color-1": "red", "high_color-1": "green"}
    # La mesure 9 n'existe pas.
    inputs = read_color_inputs(fields | {"low_color-9": "red"}, MEASURES)
    assert check_color_inputs(inputs, {1: "météo – température"}) == {}
    assert parse_color_inputs(inputs) == {
        1: {"low_color": "red", "middle_color": None, "high_color": "green"}
    }


@pytest.mark.parametrize("missing", COLOR_FIELDS)
def test_read_color_inputs_needs_every_field(missing: str) -> None:
    fields = {name: text for name, text in COLOR_FIELDS.items() if name != missing}
    with pytest.raises(KeyError):
        _ = read_color_inputs(fields, MEASURES)


@pytest.mark.parametrize("color", ["violet", "rouge", "RED", " "])
def test_check_color_inputs_explains_refusal(color: str) -> None:
    fields = COLOR_FIELDS | {"low_color-1": "red", "high_color-1": color}
    inputs = read_color_inputs(fields, MEASURES)
    assert check_color_inputs(inputs, {1: "météo – température"}) == {
        "high_color-1": "« météo – température », valeurs hautes : "
        + f"la couleur « {color} » n'existe pas."
    }


def check_threshold_texts(low: str, middle: str, high: str) -> dict[str, str]:
    fields = COLOR_FIELDS | {
        "low_threshold-1": low,
        "middle_threshold-1": middle,
        "high_threshold-1": high,
    }
    return check_color_inputs(read_color_inputs(fields, MEASURES), {1: "pluie"})


@pytest.mark.parametrize(
    ("texts", "numbers"),
    [
        (("6", "7", "8"), (6, 7, 8)),
        ((" -1,50 ", "", "0.25"), (-1.5, None, 0.25)),
        (("", "-0", ""), (None, 0, None)),
        # Se comparent comme des nombres, et non comme des textes.
        (("9", "10", "100"), (9, 10, 100)),
        (("", "", "123456789,012345"), (None, None, 123456789.012345)),
        ((" ", "", ""), (None, None, None)),
    ],
)
def test_threshold_inputs_become_numbers(
    texts: tuple[str, str, str], numbers: tuple[float | None, ...]
) -> None:
    names = ("low_threshold-1", "middle_threshold-1", "high_threshold-1")
    fields = COLOR_FIELDS | dict(zip(names, texts, strict=True))
    inputs = read_color_inputs(fields, MEASURES)
    assert check_threshold_texts(*texts) == {}
    assert tuple(parse_threshold_inputs(inputs)[1].values()) == numbers


@pytest.mark.parametrize(
    ("texts", "errors"),
    [
        (
            ("12;5", "7", "1234567890,123456"),
            {
                "low_threshold-1": "« pluie, valeurs basses » attend un nombre, "
                + "comme 12,5 ou -3, et non « 12;5 ».",
                "high_threshold-1": "« pluie, valeurs hautes » dépasse 15 chiffres.",
            },
        ),
        (
            ("8", "7,5", "9"),
            {
                "middle_threshold-1": "« pluie, milieu » : 7,5 doit être plus grand "
                + "que 8, le nombre fixé pour « valeurs basses »."
            },
        ),
        # Deux nombres égaux, même écrits autrement ou séparés par un champ vide.
        (
            ("5,0", "", "5"),
            {
                "high_threshold-1": "« pluie, valeurs hautes » : 5 doit être plus "
                + "grand que 5,0, le nombre fixé pour « valeurs basses »."
            },
        ),
    ],
)
def test_check_thresholds_explains_refusal(
    texts: tuple[str, str, str], errors: dict[str, str]
) -> None:
    assert check_threshold_texts(*texts) == errors
