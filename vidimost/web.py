"""Pages de Vidimost."""

import sqlite3
from collections.abc import Callable, Mapping
from contextlib import closing
from datetime import date, timedelta
from functools import partial
from http import HTTPStatus
from pathlib import Path

from flask import (
    Flask,
    abort,
    current_app,
    redirect,
    render_template,
    request,
    url_for,
)
from werkzeug.wrappers import Response

from vidimost.database import connect
from vidimost.day_table import make_day_headings, make_day_rows
from vidimost.display import (
    PERIOD_TYPE_LABELS,
    RESULT_LABELS,
    SUMMARY_TYPE_LABELS,
    VALUE_TYPE_LABELS,
    format_day,
    format_value,
    label_measures,
)
from vidimost.errors import SpreadsheetError
from vidimost.forms import (
    BLANK_MEASURE,
    DayInput,
    MeasureInput,
    SummaryInput,
    check_day,
    check_day_input,
    check_measure,
    check_name,
    check_summary_inputs,
    make_summary_input,
    parse_day,
    parse_day_input,
    parse_measure,
    parse_summary_inputs,
    read_day_input,
    read_measure_input,
    read_summary_inputs,
)
from vidimost.history import DAY_SHEET, PERIOD_SHEETS, parse_history
from vidimost.importer import ImportReport, import_history
from vidimost.repository import (
    NameTakenError,
    PeriodType,
    create_group,
    create_measure,
    list_groups,
    list_measures,
    list_period_results,
    list_periods,
    list_summary_choices,
    list_tracked_measures,
    list_year_values,
    read_daily_entry,
    update_daily_entry,
    update_summary_choices,
)
from vidimost.spreadsheet import read_sheets
from vidimost.summary_table import make_headings, make_rows

# Seuls noms d'hôte acceptés. Un site malveillant peut faire pointer son propre
# nom vers cette machine : sans ce contrôle, il pourrait lire les données.
TRUSTED_HOSTS = ["127.0.0.1", "localhost"]
# Méthodes HTTP qui lisent sans rien modifier.
READ_METHODS = {"GET", "HEAD", "OPTIONS"}
# Onglets du tableur dont l'historique est repris.
IMPORTED_SHEETS = (DAY_SHEET, *PERIOD_SHEETS)


def refuse_other_sites() -> None:
    """Empêche un autre site ouvert dans le navigateur de modifier les données.

    Le navigateur indique dans « Origin » la page d'où part une demande, et un
    site ne peut pas falsifier cet en-tête. Son absence vaut donc un refus.
    """
    own_origin = request.host_url.rstrip("/")
    if request.method not in READ_METHODS and request.origin != own_origin:
        abort(403, "Cette demande ne vient pas de Vidimost.")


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


def render_summary_choices(
    connection: sqlite3.Connection,
    inputs: Mapping[int, SummaryInput] | None = None,
    errors: Mapping[int, str] | None = None,
) -> str:
    groups = list_groups(connection)
    measures = [
        measure
        for measure in list_measures(connection)
        if measure["value_type"] == "number"
    ]
    saved_inputs = {
        id: make_summary_input(choice)
        for id, choice in list_summary_choices(connection).items()
    }
    return render_template(
        "summary_choices.html",
        groups=groups,
        measures=measures,
        measure_labels=label_measures(groups, measures),
        summary_type_labels=SUMMARY_TYPE_LABELS,
        # Une mesure créée depuis l'ouverture de la page garde ses choix enregistrés.
        choices=saved_inputs | dict(inputs or {}),
        errors=errors or {},
        # Ajouté à l'adresse par `submit_summary_choices`.
        is_saved="saved" in request.args,
    )


def show_summary_choices(database_path: Path) -> str:
    with closing(connect(database_path)) as connection:
        return render_summary_choices(connection)


def submit_summary_choices(database_path: Path) -> Response | tuple[str, HTTPStatus]:
    with closing(connect(database_path)) as connection:
        measures = list_measures(connection)
        inputs = read_summary_inputs(request.form, measures)
        labels = label_measures(list_groups(connection), measures)
        errors = check_summary_inputs(inputs, measures, labels)
        if errors:
            page = render_summary_choices(connection, inputs, errors)
            return page, HTTPStatus.UNPROCESSABLE_ENTITY
        update_summary_choices(connection, parse_summary_inputs(inputs))
    return redirect(url_for("show_summary_choices", saved=1), HTTPStatus.SEE_OTHER)


def show_summaries(
    database_path: Path, read_today: Callable[[], date], period_type: PeriodType
) -> str:
    with closing(connect(database_path)) as connection:
        headings = make_headings(
            list_groups(connection),
            list_measures(connection),
            list_summary_choices(connection),
        )
        periods = list_periods(connection, period_type)
        results = list_period_results(connection, period_type)
    return render_template(
        "summaries.html",
        period_type=period_type,
        period_type_labels=PERIOD_TYPE_LABELS,
        result_labels=RESULT_LABELS,
        headings=headings,
        rows=make_rows(period_type, periods, headings, results, read_today()),
    )


def show_day_values(database_path: Path, year: int | None = None) -> str:
    """Se limite à une année, car toutes les journées feraient trop de lignes."""
    with closing(connect(database_path)) as connection:
        headings = make_day_headings(list_groups(connection), list_measures(connection))
        years = [start_day.year for start_day in list_periods(connection, "year")]
        shown_year = years[0] if year is None and years else year
        # Écarte aussi une année que Python ne sait pas représenter, comme 0.
        days = list_year_values(connection, shown_year) if shown_year in years else {}
    return render_template(
        "day_values.html",
        period_type_labels=PERIOD_TYPE_LABELS,
        years=years,
        shown_year=shown_year,
        headings=headings,
        rows=make_day_rows(headings, days),
    )


def choose_day(read_today: Callable[[], date]) -> Response:
    """Mène à la journée demandée par le champ de date, ou à aujourd'hui."""
    day = request.args.get("day") or read_today().isoformat()
    return redirect(url_for("show_day", day_text=day), HTTPStatus.SEE_OTHER)


def format_values(values: Mapping[int, float | str]) -> dict[int, str]:
    return {measure_id: format_value(value) for measure_id, value in values.items()}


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


def render_import(report: ImportReport | None = None, error: str | None = None) -> str:
    additions = report and {
        "Groupes": report["groups"],
        "Mesures": report["measures"],
        "Journées": report["days"],
        "Valeurs": report["values"],
        "Commentaires": report["comments"],
    }
    return render_template(
        "import.html",
        report=report,
        additions=additions,
        error=error,
        sheet_names=", ".join(f"« {name} »" for name in IMPORTED_SHEETS),
    )


def submit_import(
    database_path: Path, read_today: Callable[[], date]
) -> str | tuple[str, HTTPStatus]:
    """Répond sans redirection, car le compte rendu n'est conservé nulle part.

    Recharger la page renvoie le fichier, ce qui n'ajoute rien de plus.
    """
    file = request.files.get("file")
    # Le navigateur envoie un fichier sans nom quand aucun n'est choisi.
    if file is None or not file.filename:
        error = "Aucun fichier n'est choisi."
        return render_import(error=error), HTTPStatus.UNPROCESSABLE_ENTITY
    try:
        history = parse_history(read_sheets(file.stream, IMPORTED_SHEETS), read_today())
        with closing(connect(database_path)) as connection:
            return render_import(import_history(connection, history))
    except SpreadsheetError as error:
        message = f"Rien n'a été importé. {error}"
        return render_import(error=message), HTTPStatus.UNPROCESSABLE_ENTITY
    except sqlite3.Error as error:
        current_app.logger.exception("L'import a échoué.")
        message = f"Rien n'a été importé. La base a refusé l'enregistrement : {error}."
        return render_import(error=message), HTTPStatus.INTERNAL_SERVER_ERROR


def create_app(
    database_path: Path, read_today: Callable[[], date] = date.today
) -> Flask:
    app = Flask(__name__)
    app.config["TRUSTED_HOSTS"] = TRUSTED_HOSTS
    _ = app.before_request(refuse_other_sites)
    app.add_url_rule("/", "open_today", partial(choose_day, read_today))
    app.add_url_rule(
        "/measures", "show_measures", partial(show_measures, database_path)
    )
    app.add_url_rule(
        "/summary-choices",
        "show_summary_choices",
        partial(show_summary_choices, database_path),
    )
    app.add_url_rule(
        "/summary-choices",
        "submit_summary_choices",
        partial(submit_summary_choices, database_path),
        methods=["POST"],
    )
    app.add_url_rule(
        "/summaries/<any(week, month, year):period_type>",
        "show_summaries",
        partial(show_summaries, database_path, read_today),
    )
    # Flask exige la même fonction pour les deux adresses d'une page.
    show_values = partial(show_day_values, database_path)
    app.add_url_rule("/summaries/day", "show_day_values", show_values)
    app.add_url_rule("/summaries/day/<int:year>", "show_day_values", show_values)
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
    app.add_url_rule("/import", "show_import", render_import)
    app.add_url_rule(
        "/import",
        "submit_import",
        partial(submit_import, database_path, read_today),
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
