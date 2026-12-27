"""Contrôle des valeurs saisies dans les formulaires."""

from collections.abc import Collection, Mapping
from typing import TypedDict

from vidimost.repository import NewMeasure

# Limites du modèle de données.
NAME_MAX_LENGTH = 50
UNIT_MAX_LENGTH = 10
# Au-delà, une valeur affichée n'aurait plus de sens.
DECIMALS_MAX = 10


class MeasureInput(TypedDict):
    """Ce qui est tapé dans le formulaire, à réafficher tel quel après un refus."""

    group_id: str
    name: str
    value_type: str
    unit: str
    decimals: str


# Formulaire de mesure avant toute saisie.
BLANK_MEASURE: MeasureInput = {
    "group_id": "",
    "name": "",
    "value_type": "number",
    "unit": "",
    "decimals": "1",
}


def check_name(label: str, name: str) -> str | None:
    """Rend le message à afficher si le nom est refusé."""
    if not name:
        return f"{label} est vide."
    if len(name) > NAME_MAX_LENGTH:
        return f"{label} dépasse {NAME_MAX_LENGTH} caractères."
    return None


def read_measure_input(fields: Mapping[str, str]) -> MeasureInput:
    return {
        "group_id": fields.get("group_id", ""),
        "name": fields.get("name", ""),
        "value_type": fields.get("value_type", ""),
        "unit": fields.get("unit", ""),
        "decimals": fields.get("decimals", ""),
    }


def check_measure(values: MeasureInput, group_ids: Collection[int]) -> dict[str, str]:
    """Rend le message à afficher pour chaque champ refusé."""
    errors: dict[str, str] = {}
    if values["group_id"] not in map(str, group_ids):
        errors["group_id"] = "Le groupe choisi n'existe pas."
    name_error = check_name("Le nom de la mesure", values["name"].strip())
    if name_error:
        errors["name"] = name_error
    if values["value_type"] == "number":
        return errors | check_number_settings(values)
    # L'unité et les décimales ne sont pas demandées pour un texte.
    if values["value_type"] != "text":
        errors["value_type"] = "Le type doit être « nombre » ou « texte »."
    return errors


def check_number_settings(values: MeasureInput) -> dict[str, str]:
    errors: dict[str, str] = {}
    if len(values["unit"].strip()) > UNIT_MAX_LENGTH:
        errors["unit"] = f"L'unité dépasse {UNIT_MAX_LENGTH} caractères."
    if values["decimals"].strip() not in map(str, range(DECIMALS_MAX + 1)):
        errors["decimals"] = (
            f"Le nombre de décimales doit être un entier de 0 à {DECIMALS_MAX}."
        )
    return errors


def parse_measure(values: MeasureInput) -> NewMeasure:
    """Suppose des valeurs acceptées par `check_measure`."""
    group_id, name = int(values["group_id"]), values["name"].strip()
    if values["value_type"] == "text":
        return {
            "group_id": group_id,
            "name": name,
            "value_type": "text",
            "unit": None,
            "decimals": None,
        }
    return {
        "group_id": group_id,
        "name": name,
        "value_type": "number",
        "unit": values["unit"].strip() or None,
        "decimals": int(values["decimals"]),
    }
