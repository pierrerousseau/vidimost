"""Pages de Vidimost."""

import sqlite3
from collections.abc import Callable, Mapping
from contextlib import closing
from datetime import date, timedelta
from functools import partial
from http import HTTPStatus
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request, url_for
from werkzeug.wrappers import Response

from vidimost.database import connect
from vidimost.display import format_day, format_number
from vidimost.forms import (
    BLANK_MEASURE,
    DayInput,
    MeasureInput,
    check_day,
    check_day_input,
    check_measure,
    check_name,
    parse_day,
    parse_day_input,
    parse_measure,
    read_day_input,
    read_measure_input,
)
from vidimost.repository import (
    NameTakenError,
    ValueType,
    create_group,
    create_measure,
    list_groups,
    list_measures,
    list_tracked_measures,
    read_daily_entry,
    update_daily_entry,
)

# Seuls noms d'hôte acceptés. Un site malveillant peut faire pointer son propre
# nom vers cette machine : sans ce contrôle, il pourrait lire les données.
TRUSTED_HOSTS = ["127.0.0.1", "localhost"]
# Méthodes HTTP qui lisent sans rien modifier.
READ_METHODS = {"GET", "HEAD", "OPTIONS"}
# Noms affichés des types de mesure.
VALUE_TYPE_LABELS: dict[ValueType, str] = {"number": "nombre", "text": "texte"}


def refuse_other_sites() -> None:
    """Empêche un autre site ouvert dans le navigateur de modifier les données.

    Le navigateur indique dans « Origin » la page d'où part une demande, et un
    site ne peut pas falsifier cet en-tête. Son absence vaut donc un refus.
    """
    own_origin = request.host_url.rstrip("/")
    if request.method not in READ_METHODS and request.origin != own_origin:
        abort(403, "Cette demande ne vient pas de Vidimost.")


def show_home(database_path: Path) -> str:
    with closing(connect(database_path)) as connection:
        measures = list_measures(connection)
    return render_template("home.html", measures=measures)


def render_measures(
    connection: sqlite3.Connection,
    group_name: str = "",
    group_error: str | None = None,
    measure_input: MeasureInput = BLANK_MEASURE,
    measure_errors: Mapping[str, str] | None = None,
) -> str:
    return render_template(
        "measures.html",
        groups=list_groups(connection),
        measures=list_measures(connection),
        value_type_labels=VALUE_TYPE_LABELS,
        group_name=group_name,
        group_error=group_error,
        measure_input=measure_input,
        measure_errors=measure_errors or {},
    )


def show_measures(database_path: Path) -> str:
    with closing(connect(database_path)) as connection:
        return render_measures(connection)


def submit_group(database_path: Path) -> Response | tuple[str, HTTPStatus]:
    typed_name = request.form.get("name", "")
    name = typed_name.strip()
    error = check_name("Le nom du groupe", name)
    with closing(connect(database_path)) as connection:
        if error is None:
            try:
                create_group(connection, name)
                # Une redirection, pour que recharger la page n'ajoute rien.
                return redirect(url_for("show_measures"), HTTPStatus.SEE_OTHER)
            except NameTakenError:
                error = f"Le nom du groupe est déjà pris : « {name} »."
        page = render_measures(connection, typed_name, error)
    return page, HTTPStatus.UNPROCESSABLE_ENTITY


def submit_measure(database_path: Path) -> Response | tuple[str, HTTPStatus]:
    values = read_measure_input(request.form)
    with closing(connect(database_path)) as connection:
        group_ids = [group["id"] for group in list_groups(connection)]
        errors = check_measure(values, group_ids)
        if not errors:
            measure = parse_measure(values)
            try:
                create_measure(connection, measure)
                return redirect(url_for("show_measures"), HTTPStatus.SEE_OTHER)
            except NameTakenError:
                errors["name"] = (
                    "Le nom de la mesure est déjà pris dans ce groupe : "
                    f"« {measure['name']} »."
                )
        page = render_measures(connection, measure_input=values, measure_errors=errors)
    return page, HTTPStatus.UNPROCESSABLE_ENTITY


def choose_day(read_today: Callable[[], date]) -> Response:
    """Mène à la journée demandée par le champ de date, ou à aujourd'hui."""
    day = request.args.get("day") or read_today().isoformat()
    return redirect(url_for("show_day", day_text=day), HTTPStatus.SEE_OTHER)


def format_values(values: Mapping[int, float | str]) -> dict[int, str]:
    return {
        measure_id: value if isinstance(value, str) else format_number(value)
        for measure_id, value in values.items()
    }


def render_day(
    connection: sqlite3.Connection,
    day: date,
    today: date,
    day_input: DayInput | None = None,
    errors: Mapping[int, str] | None = None,
) -> str:
    entry = read_daily_entry(connection, day)
    values, comment = format_values(entry["values"]), entry["comment"] or ""
    if day_input is not None:
        # Une mesure créée depuis l'ouverture du formulaire garde sa valeur
        # enregistrée : un champ vide l'effacerait à l'envoi suivant.
        values, comment = values | day_input["values"], day_input["comment"]
    return render_template(
        "day.html",
        day=day,
        day_label=format_day(day),
        today=today,
        previous_day=day - timedelta(days=1) if day > date.min else None,
        next_day=day + timedelta(days=1) if day < today else None,
        groups=list_groups(connection),
        measures=list_tracked_measures(connection),
        values=values,
        comment=comment,
        errors=errors or {},
        # Ajouté à l'adresse par `submit_day`.
        is_saved="saved" in request.args,
    )


def refuse_day(error: str | None) -> tuple[str, HTTPStatus]:
    return render_template("day_error.html", error=error), HTTPStatus.NOT_FOUND


def show_day(
    database_path: Path, read_today: Callable[[], date], day_text: str
) -> str | tuple[str, HTTPStatus]:
    day, today = parse_day(day_text), read_today()
    error = check_day(day_text, day, today)
    if day is None or error is not None:
        return refuse_day(error)
    with closing(connect(database_path)) as connection:
        return render_day(connection, day, today)


def submit_day(
    database_path: Path, read_today: Callable[[], date], day_text: str
) -> Response | tuple[str, HTTPStatus]:
    day, today = parse_day(day_text), read_today()
    error = check_day(day_text, day, today)
    if day is None or error is not None:
        return refuse_day(error)
    with closing(connect(database_path)) as connection:
        measures = list_tracked_measures(connection)
        day_input = read_day_input(request.form, measures)
        errors = check_day_input(day_input, measures)
        if errors:
            page = render_day(connection, day, today, day_input, errors)
            return page, HTTPStatus.UNPROCESSABLE_ENTITY
        update_daily_entry(connection, day, parse_day_input(day_input, measures))
    return redirect(url_for("show_day", day_text=day, saved=1), HTTPStatus.SEE_OTHER)


def create_app(
    database_path: Path, read_today: Callable[[], date] = date.today
) -> Flask:
    app = Flask(__name__)
    app.config["TRUSTED_HOSTS"] = TRUSTED_HOSTS
    _ = app.before_request(refuse_other_sites)
    app.add_url_rule("/", "show_home", partial(show_home, database_path))
    app.add_url_rule(
        "/measures", "show_measures", partial(show_measures, database_path)
    )
    app.add_url_rule("/days", "choose_day", partial(choose_day, read_today))
    app.add_url_rule(
        "/days/<day_text>", "show_day", partial(show_day, database_path, read_today)
    )
    app.add_url_rule(
        "/days/<day_text>",
        "submit_day",
        partial(submit_day, database_path, read_today),
        methods=["POST"],
    )
    app.add_url_rule(
        "/measures",
        "submit_measure",
        partial(submit_measure, database_path),
        methods=["POST"],
    )
    app.add_url_rule(
        "/measure-groups",
        "submit_group",
        partial(submit_group, database_path),
        methods=["POST"],
    )
    return app
