"""Pages de Vidimost."""

import sqlite3
from collections.abc import Mapping
from contextlib import closing
from functools import partial
from http import HTTPStatus
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request, url_for
from werkzeug.wrappers import Response

from vidimost.database import connect
from vidimost.forms import (
    BLANK_MEASURE,
    MeasureInput,
    check_measure,
    check_name,
    parse_measure,
    read_measure_input,
)
from vidimost.repository import (
    NameTakenError,
    ValueType,
    create_group,
    create_measure,
    list_groups,
    list_measures,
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


def create_app(database_path: Path) -> Flask:
    app = Flask(__name__)
    app.config["TRUSTED_HOSTS"] = TRUSTED_HOSTS
    _ = app.before_request(refuse_other_sites)
    app.add_url_rule("/", "show_home", partial(show_home, database_path))
    app.add_url_rule(
        "/measures", "show_measures", partial(show_measures, database_path)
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
