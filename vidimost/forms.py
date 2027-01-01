"""Contrôle des valeurs saisies dans les formulaires."""

import re
from collections import Counter
from collections.abc import Collection, Iterable, Mapping, Sequence
from datetime import date
from itertools import pairwise
from typing import TypedDict

from vidimost.display import (
    COLOR_LABELS,
    COLOR_POSITION_LABELS,
    COLOR_THRESHOLDS,
    COMMENT_CATEGORY_LABELS,
    SUMMARY_TYPE_LABELS,
    WEATHER_LABELS,
    format_number,
    label_measures,
)
from vidimost.repository import (
    Color,
    ColorChoice,
    CommentCategory,
    DailyEntryUpdate,
    Measure,
    MeasureGroup,
    MeasureSettings,
    NewMeasure,
    SimpleSummaryType,
    SummaryChoice,
    Thresholds,
    WeatherColumn,
)

# Limites du modèle de données.
NAME_MAX_LENGTH = 50
UNIT_MAX_LENGTH = 10
# Au-delà, une valeur affichée n'aurait plus de sens.
DECIMALS_MAX = 10
# Nombre tel qu'il se tape, avec une virgule ou un point. Python accepterait aussi
# « 1e5 », « 1_000 » ou « nan ».
NUMBER = re.compile(r"-?[0-9]+(?:[.,][0-9]+)?")
# Au-delà, SQLite arrondirait le nombre : https://www.sqlite.org/floatingpoint.html
NUMBER_MAX_DIGITS = 15


class MeasureInput(TypedDict):
    """Ce qui est tapé dans le formulaire, à réafficher tel quel après un refus."""

    group_id: str
    name: str
    value_type: str
    unit: str
    decimals: str


class SettingsInput(MeasureInput):
    """Réglages tapés pour une mesure existante, à réafficher tels quels."""

    is_tracked: bool


class DayInput(TypedDict):
    """Ce qui est tapé pour une journée, à réafficher tel quel après un refus."""

    # Par identifiant de mesure, seulement pour les champs reçus.
    values: dict[int, str]
    # Un commentaire par ligne.
    comments: dict[CommentCategory, str]


class SummaryInput(TypedDict):
    """Ce qui est choisi pour une mesure, à réafficher tel quel après un refus."""

    summary_types: set[SimpleSummaryType]
    # Identifiant de la mesure qui sert de poids, ou texte vide pour « aucune ».
    weight_id: str


class ColorInput(TypedDict):
    """Ce qui est choisi pour une mesure, à réafficher tel quel après un refus."""

    # Une couleur, ou un texte vide pour « blanc ».
    low_color: str
    middle_color: str
    high_color: str
    # Un nombre fixé, ou un texte vide pour suivre les valeurs de la mesure.
    low_threshold: str
    middle_threshold: str
    high_threshold: str


# Formulaire de mesure avant toute saisie.
BLANK_MEASURE: MeasureInput = {
    "group_id": "",
    "name": "",
    "value_type": "number",
    "unit": "",
    "decimals": "1",
}


def parse_day(text: str) -> date | None:
    """Rend `None` si la date n'existe pas ou n'est pas écrite AAAA-MM-JJ."""
    try:
        day = date.fromisoformat(text)
    except ValueError:
        return None
    # Python accepte aussi 20261227 ou 2026-W52-7 : une journée aurait alors
    # plusieurs adresses.
    return day if day.isoformat() == text else None


def check_day(text: str, day: date | None, today: date) -> str | None:
    """Rend le message à afficher si la journée est refusée."""
    if day is None:
        return f"La date « {text} » n'existe pas."
    if day > today:
        return "Cette journée n'a pas encore commencé : elle ne peut pas être saisie."
    return None


def check_date(label: str, text: str) -> str | None:
    if not text:
        return f"{label} est vide."
    return None if parse_day(text) else f"La date « {text} » n'existe pas."


def check_date_range(start_text: str, end_text: str) -> dict[str, str]:
    """Rend le message à afficher pour chaque date refusée."""
    errors = {
        "start": check_date("La date de début", start_text),
        "end": check_date("La date de fin", end_text),
    }
    # Deux dates écrites AAAA-MM-JJ se comparent comme des textes.
    if not any(errors.values()) and start_text > end_text:
        return {"start": "La date de début est après la date de fin."}
    return {name: error for name, error in errors.items() if error is not None}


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


def list_received_ids(
    fields: Mapping[str, str], name: str, ids: Iterable[int]
) -> list[int]:
    """Rend les identifiants connus dont le champ `name` est reçu, dans l'ordre reçu.

    Un navigateur envoie les champs dans l'ordre où la page les affiche : c'est ainsi
    que l'ordre choisi est transmis.
    """
    ids_by_field = {f"{name}-{id}": id for id in ids}
    return [ids_by_field[field] for field in fields if field in ids_by_field]


def read_group_names(
    fields: Mapping[str, str], groups: Sequence[MeasureGroup]
) -> dict[int, str]:
    """Ne rend que les groupes présents dans le formulaire, dans l'ordre reçu."""
    ids = list_received_ids(fields, "group_name", (group["id"] for group in groups))
    return {id: fields[f"group_name-{id}"] for id in ids}


def make_settings_input(measure: Measure, is_tracked: bool) -> SettingsInput:
    """Permet à la page d'afficher de la même façon un réglage enregistré ou refusé."""
    return {
        "group_id": str(measure["group_id"]),
        "name": measure["name"],
        "value_type": measure["value_type"],
        "unit": measure["unit"] or "",
        "decimals": "" if measure["decimals"] is None else str(measure["decimals"]),
        "is_tracked": is_tracked,
    }


def read_settings_input(fields: Mapping[str, str], measure: Measure) -> SettingsInput:
    """Le type vient de la mesure, et non du formulaire : il ne peut pas changer."""
    id, is_text = measure["id"], measure["value_type"] == "text"
    return {
        "group_id": fields[f"group_id-{id}"],
        "name": fields[f"name-{id}"],
        "value_type": measure["value_type"],
        "unit": "" if is_text else fields[f"unit-{id}"],
        "decimals": "" if is_text else fields[f"decimals-{id}"],
        "is_tracked": f"is_tracked-{id}" in fields,
    }


def read_settings_inputs(
    fields: Mapping[str, str], measures: Sequence[Measure]
) -> dict[int, SettingsInput]:
    """Ne rend que les mesures présentes dans le formulaire, dans l'ordre reçu.

    Une mesure y est reconnue à son nom, car une case décochée n'est pas envoyée.
    S'il manque un autre champ, la demande est refusée, plutôt que d'effacer un
    réglage sans le dire.
    """
    measures_by_id = {measure["id"]: measure for measure in measures}
    return {
        id: read_settings_input(fields, measures_by_id[id])
        for id in list_received_ids(fields, "name", measures_by_id)
    }


def explain_refusal(label: str, error: str) -> str:
    """Précise l'élément refusé, car la page en montre plusieurs."""
    return f"« {label} » : {error[0].lower()}{error[1:]}"


def check_group_names(
    names: Mapping[int, str], groups: Sequence[MeasureGroup]
) -> dict[str, str]:
    """Rend le message à afficher pour chaque champ refusé."""
    saved_names = {group["id"]: group["name"] for group in groups}
    new_names = {id: name.strip() for id, name in names.items()}
    counts = Counter((saved_names | new_names).values())
    errors = {
        id: check_name("Le nom du groupe", name)
        or (
            f"Le nom « {name} » est déjà pris par un autre groupe."
            if counts[name] > 1 and name != saved_names[id]
            else None
        )
        for id, name in new_names.items()
    }
    return {
        f"group_name-{id}": explain_refusal(saved_names[id], error)
        for id, error in errors.items()
        if error is not None
    }


def check_measure_places(
    inputs: Mapping[int, SettingsInput],
    measures: Sequence[Measure],
    groups: Sequence[MeasureGroup],
) -> dict[int, str]:
    """Rend le message à afficher pour chaque mesure dont le nom est déjà pris.

    Deux mesures peuvent échanger leurs noms ou leurs groupes : seul compte le
    résultat final.
    """
    group_names = {str(group["id"]): group["name"] for group in groups}
    saved_places = {
        measure["id"]: (str(measure["group_id"]), measure["name"])
        for measure in measures
    }
    new_places = {
        id: (values["group_id"], values["name"].strip())
        for id, values in inputs.items()
    }
    counts = Counter((saved_places | new_places).values())
    return {
        id: f"Le nom « {name} » est déjà pris dans le groupe "
        + f"« {group_names[group_id]} »."
        for id, (group_id, name) in new_places.items()
        if group_id in group_names
        and counts[group_id, name] > 1
        and (group_id, name) != saved_places[id]
    }


def check_settings_inputs(
    inputs: Mapping[int, SettingsInput],
    measures: Sequence[Measure],
    groups: Sequence[MeasureGroup],
) -> dict[str, str]:
    """Rend le message à afficher pour chaque champ refusé."""
    labels = label_measures(groups, measures)
    group_ids = [group["id"] for group in groups]
    place_errors = check_measure_places(inputs, measures, groups)
    # `check_measure` passe en dernier : un nom vide est signalé comme vide, même si
    # deux mesures n'en ont plus.
    return {
        f"name-{id}": explain_refusal(labels[id], error)
        for id, error in place_errors.items()
    } | {
        f"{field}-{id}": explain_refusal(labels[id], error)
        for id, values in inputs.items()
        for field, error in check_measure(values, group_ids).items()
    }


def parse_settings_input(values: SettingsInput) -> MeasureSettings:
    measure = parse_measure(values)
    return {
        "group_id": measure["group_id"],
        "name": measure["name"],
        "unit": measure["unit"],
        "decimals": measure["decimals"],
        "is_tracked": values["is_tracked"],
    }


def parse_settings_inputs(
    inputs: Mapping[int, SettingsInput],
) -> dict[int, MeasureSettings]:
    """Suppose des réglages acceptés par `check_settings_inputs`."""
    return {id: parse_settings_input(values) for id, values in inputs.items()}


def read_day_input(fields: Mapping[str, str], measures: Sequence[Measure]) -> DayInput:
    """Refuse une demande sans les champs de commentaires, au lieu de tout effacer.

    Une page ouverte avant la mise à jour de Vidimost n'a que l'ancien champ.
    """
    names = {measure["id"]: f"measure-{measure['id']}" for measure in measures}
    return {
        "values": {id: fields[name] for id, name in names.items() if name in fields},
        "comments": {
            category: fields[f"{category}-comments"]
            for category in COMMENT_CATEGORY_LABELS
        },
    }


def check_number(name: str, text: str) -> str | None:
    """Rend le message à afficher si le nombre est refusé."""
    if not NUMBER.fullmatch(text):
        return f"« {name} » attend un nombre, comme 12,5 ou -3, et non « {text} »."
    if sum(map(str.isdigit, text)) > NUMBER_MAX_DIGITS:
        return f"« {name} » dépasse {NUMBER_MAX_DIGITS} chiffres."
    return None


def check_day_input(day_input: DayInput, measures: Sequence[Measure]) -> dict[int, str]:
    """Rend le message à afficher pour chaque mesure refusée."""
    errors = {
        measure["id"]: check_number(measure["name"], text)
        for measure in measures
        if measure["value_type"] == "number"
        and (text := day_input["values"].get(measure["id"], "").strip())
    }
    return {id: error for id, error in errors.items() if error is not None}


def parse_number(text: str) -> float:
    # Ajouter zéro change « -0 » en 0.
    return float(text.replace(",", ".")) + 0.0


def parse_comments(text: str) -> list[str]:
    """Rend un commentaire par ligne, sans ligne vide ni doublon."""
    lines = map(str.strip, text.splitlines())
    # Un dictionnaire garde l'ordre de saisie, et chaque commentaire une seule fois.
    return list(dict.fromkeys(filter(None, lines)))


def parse_day_input(
    day_input: DayInput, measures: Sequence[Measure]
) -> DailyEntryUpdate:
    """Suppose des valeurs acceptées par `check_day_input`."""
    number_ids = {
        measure["id"] for measure in measures if measure["value_type"] == "number"
    }
    texts = {id: text.strip() for id, text in day_input["values"].items()}
    return {
        "values": {
            id: (parse_number(text) if id in number_ids else text) if text else None
            for id, text in texts.items()
        },
        "comments": {
            category: parse_comments(text)
            for category, text in day_input["comments"].items()
        },
    }


def make_summary_input(choice: SummaryChoice) -> SummaryInput:
    """Permet à la page d'afficher de la même façon un choix enregistré ou refusé."""
    weight_id = choice["weight_id"]
    return {
        "summary_types": choice["summary_types"],
        "weight_id": "" if weight_id is None else str(weight_id),
    }


def read_summary_inputs(
    fields: Mapping[str, str], measures: Sequence[Measure]
) -> dict[int, SummaryInput]:
    """Ne rend que les mesures présentes dans le formulaire.

    Une case décochée n'est pas envoyée, alors que la liste des poids l'est toujours :
    c'est elle qui distingue une mesure sans résumé d'une mesure absente de la page.
    """
    return {
        id: {
            "summary_types": {
                summary_type
                for summary_type in SUMMARY_TYPE_LABELS
                if f"{summary_type}-{id}" in fields
            },
            "weight_id": fields[f"weight-{id}"],
        }
        for id in (measure["id"] for measure in measures)
        if f"weight-{id}" in fields
    }


def check_weight(
    label: str, id: int, weight_id: str, measures: Sequence[Measure]
) -> str | None:
    """Rend le message à afficher si le poids est refusé."""
    if not weight_id:
        return None
    value_types = {str(measure["id"]): measure["value_type"] for measure in measures}
    if weight_id not in value_types:
        return f"« {label} » : la mesure choisie comme poids n'existe pas."
    if weight_id == str(id):
        return f"« {label} » ne peut pas être son propre poids."
    if value_types[weight_id] != "number":
        return f"« {label} » : la mesure choisie comme poids est de type texte."
    return None


def check_summary_inputs(
    inputs: Mapping[int, SummaryInput],
    measures: Sequence[Measure],
    measure_labels: Mapping[int, str],
) -> dict[int, str]:
    """Rend le message à afficher pour chaque mesure refusée."""
    errors = {
        id: check_weight(measure_labels[id], id, summary_input["weight_id"], measures)
        for id, summary_input in inputs.items()
    }
    return {id: error for id, error in errors.items() if error is not None}


def parse_summary_inputs(
    inputs: Mapping[int, SummaryInput],
) -> dict[int, SummaryChoice]:
    """Suppose des choix acceptés par `check_summary_inputs`."""
    return {
        id: {
            "summary_types": summary_input["summary_types"],
            "weight_id": int(summary_input["weight_id"])
            if summary_input["weight_id"]
            else None,
        }
        for id, summary_input in inputs.items()
    }


def format_threshold(threshold: float | None) -> str:
    return "" if threshold is None else format_number(threshold)


def make_color_input(choice: ColorChoice, thresholds: Thresholds) -> ColorInput:
    """Permet à la page d'afficher de la même façon un choix enregistré ou refusé."""
    return {
        "low_color": choice["low_color"] or "",
        "middle_color": choice["middle_color"] or "",
        "high_color": choice["high_color"] or "",
        "low_threshold": format_threshold(thresholds["low_threshold"]),
        "middle_threshold": format_threshold(thresholds["middle_threshold"]),
        "high_threshold": format_threshold(thresholds["high_threshold"]),
    }


def read_color_inputs(
    fields: Mapping[str, str], measures: Sequence[Measure]
) -> dict[int, ColorInput]:
    """Ne rend que les mesures présentes dans le formulaire.

    La page envoie toujours les trois listes et les trois nombres d'une mesure : s'il
    en manque un, la demande est refusée, plutôt que d'effacer un choix sans le dire.
    """
    positions = [*COLOR_THRESHOLDS, *COLOR_THRESHOLDS.values()]
    return {
        id: {
            "low_color": fields[f"low_color-{id}"],
            "middle_color": fields[f"middle_color-{id}"],
            "high_color": fields[f"high_color-{id}"],
            "low_threshold": fields[f"low_threshold-{id}"],
            "middle_threshold": fields[f"middle_threshold-{id}"],
            "high_threshold": fields[f"high_threshold-{id}"],
        }
        for id in (measure["id"] for measure in measures)
        if any(f"{position}-{id}" in fields for position in positions)
    }


def parse_color(text: str) -> Color | None:
    """Rend `None` pour le blanc, et pour une couleur qui n'existe pas."""
    return next((color for color in COLOR_LABELS if color == text), None)


def check_colors(label: str, color_input: ColorInput) -> dict[str, str]:
    """Rend le message à afficher pour chaque couleur refusée."""
    return {
        position: (
            f"« {label} », {position_label} : "
            f"la couleur « {color_input[position]} » n'existe pas."
        )
        for position, position_label in COLOR_POSITION_LABELS.items()
        if color_input[position] and parse_color(color_input[position]) is None
    }


def check_thresholds(label: str, color_input: ColorInput) -> dict[str, str]:
    """Rend le message à afficher pour chaque nombre refusé."""
    # Dans l'ordre croissant attendu, sans les champs vides.
    numbers = [
        (position, COLOR_POSITION_LABELS[color_position], text)
        for color_position, position in COLOR_THRESHOLDS.items()
        if (text := color_input[position].strip())
    ]
    errors = {
        position: error
        for position, position_label, text in numbers
        if (error := check_number(f"{label}, {position_label}", text))
    }
    if errors:
        return errors
    return {
        position: (
            f"« {label}, {position_label} » : {text} doit être plus grand que "
            f"{lower_text}, le nombre fixé pour « {lower_label} »."
        )
        for (_, lower_label, lower_text), (position, position_label, text) in pairwise(
            numbers
        )
        if parse_number(text) <= parse_number(lower_text)
    }


def check_color_inputs(
    inputs: Mapping[int, ColorInput], measure_labels: Mapping[int, str]
) -> dict[str, str]:
    """Rend le message à afficher pour chaque champ refusé."""
    return {
        f"{position}-{id}": error
        for id, color_input in inputs.items()
        for position, error in (
            check_colors(measure_labels[id], color_input)
            | check_thresholds(measure_labels[id], color_input)
        ).items()
    }


def parse_color_inputs(inputs: Mapping[int, ColorInput]) -> dict[int, ColorChoice]:
    """Suppose des choix acceptés par `check_color_inputs`."""
    return {
        id: {
            "low_color": parse_color(color_input["low_color"]),
            "middle_color": parse_color(color_input["middle_color"]),
            "high_color": parse_color(color_input["high_color"]),
        }
        for id, color_input in inputs.items()
    }


def parse_threshold(text: str) -> float | None:
    return parse_number(text.strip()) if text.strip() else None


def parse_threshold_inputs(inputs: Mapping[int, ColorInput]) -> dict[int, Thresholds]:
    """Suppose des nombres acceptés par `check_color_inputs`."""
    return {
        id: {
            "low_threshold": parse_threshold(color_input["low_threshold"]),
            "middle_threshold": parse_threshold(color_input["middle_threshold"]),
            "high_threshold": parse_threshold(color_input["high_threshold"]),
        }
        for id, color_input in inputs.items()
    }


def make_weather_input(
    measure_ids: Mapping[WeatherColumn, int],
) -> dict[WeatherColumn, str]:
    """Rend chaque colonne, avec un texte vide pour celles qui ne sont pas importées."""
    return {
        name: str(measure_ids[name]) if name in measure_ids else ""
        for name in WEATHER_LABELS
    }


def read_weather_input(fields: Mapping[str, str]) -> dict[WeatherColumn, str]:
    return {name: fields.get(name, "") for name in WEATHER_LABELS}


def check_weather_input(
    weather_input: Mapping[WeatherColumn, str], measure_ids: Collection[int]
) -> dict[WeatherColumn, str]:
    """Rend le message à afficher pour chaque colonne refusée."""
    chosen: dict[WeatherColumn, str] = {
        name: text for name, text in weather_input.items() if text
    }
    if not chosen:
        first_name = next(iter(WEATHER_LABELS))
        return {first_name: "Choisissez une mesure pour au moins une colonne."}
    known_ids = set(map(str, measure_ids))
    errors: dict[WeatherColumn, str] = {}
    receivers: dict[str, WeatherColumn] = {}
    for name, text in chosen.items():
        if text not in known_ids:
            errors[name] = "La mesure choisie n'existe plus."
        elif receivers.setdefault(text, name) != name:
            label = WEATHER_LABELS[receivers[text]]
            errors[name] = f"Cette mesure reçoit déjà la colonne « {label} »."
    return errors


def parse_weather_input(
    weather_input: Mapping[WeatherColumn, str],
) -> dict[WeatherColumn, int]:
    """Suppose des choix acceptés par `check_weather_input`."""
    return {name: int(text) for name, text in weather_input.items() if text}
