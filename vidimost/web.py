"""Pages de Vidimost."""

import sqlite3
from collections.abc import Callable, Collection, Mapping, Sequence
from contextlib import closing
from datetime import date, timedelta
from functools import partial
from http import HTTPStatus
from pathlib import Path
from typing import IO, TypedDict, cast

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

from vidimost.chart import (
    HEIGHT,
    MARGIN_BOTTOM,
    MARGIN_RIGHT,
    WIDTH,
    make_chart,
)
from vidimost.database import connect
from vidimost.day_table import make_day_headings, make_day_rows
from vidimost.display import (
    COLOR_LABELS,
    COLOR_POSITION_LABELS,
    COLOR_THRESHOLDS,
    COMMENT_CATEGORY_LABELS,
    PERIOD_TYPE_LABELS,
    RESULT_LABELS,
    SUMMARY_TYPE_LABELS,
    VALUE_TYPE_LABELS,
    WEATHER_LABELS,
    ThresholdPosition,
    describe_loss,
    find_period_end,
    format_automatic_number,
    format_day,
    format_value,
    label_measure_deletion,
    label_measures,
)
from vidimost.errors import SpreadsheetError, WeatherFileError
from vidimost.evolution import (
    POINT_SPAN_LABELS,
    SHORTCUT_LABELS,
    Point,
    PointSpan,
    choose_summary_type,
    find_shortcut_start,
    label_available_types,
    make_day_points,
    make_period_points,
    pick_period_values,
)
from vidimost.forms import (
    BLANK_MEASURE,
    ColorInput,
    DayInput,
    MeasureInput,
    SettingsInput,
    SummaryInput,
    check_color_inputs,
    check_date_range,
    check_day,
    check_day_input,
    check_group_names,
    check_measure,
    check_name,
    check_settings_inputs,
    check_summary_inputs,
    check_weather_input,
    make_color_input,
    make_settings_input,
    make_summary_input,
    make_weather_input,
    parse_color_inputs,
    parse_day,
    parse_day_input,
    parse_measure,
    parse_settings_inputs,
    parse_summary_inputs,
    parse_threshold_inputs,
    parse_weather_input,
    read_color_inputs,
    read_day_input,
    read_group_names,
    read_measure_input,
    read_settings_inputs,
    read_summary_inputs,
    read_weather_input,
)
from vidimost.history import DAY_SHEET, parse_history
from vidimost.importer import import_history, import_weather
from vidimost.open_meteo import (
    WEATHER_TITLES,
    match_columns,
    parse_weather,
    read_weather_table,
)
from vidimost.period_comments import gather_period_comments
from vidimost.repository import (
    GroupNotEmptyError,
    ImportRejection,
    Measure,
    NameTakenError,
    PeriodResults,
    PeriodType,
    SummaryType,
    Thresholds,
    ValuesChangedError,
    WeatherColumn,
    WeightInUseError,
    create_group,
    create_measure,
    delete_group,
    delete_measure,
    list_change_ranges,
    list_color_choices,
    list_colored_values,
    list_day_comments,
    list_days,
    list_groups,
    list_measure_values,
    list_measures,
    list_number_values,
    list_period_results,
    list_periods,
    list_summary_choices,
    list_thresholds,
    list_tracked_measures,
    list_weather_measures,
    list_year_values,
    read_daily_entry,
    update_color_choices,
    update_daily_entry,
    update_measure_settings,
    update_summary_choices,
)
from vidimost.shades import Scale, find_automatic_numbers, make_value_scale
from vidimost.spreadsheet import read_sheets
from vidimost.summary_table import (
    SummaryShading,
    make_change_scales,
    make_headings,
    make_rows,
)

# Seuls noms d'hôte acceptés. Un site malveillant peut faire pointer son propre
# nom vers cette machine : sans ce contrôle, il pourrait lire les données.
TRUSTED_HOSTS = ["127.0.0.1", "localhost"]
# Méthodes HTTP qui lisent sans rien modifier.
READ_METHODS = {"GET", "HEAD", "OPTIONS"}
# Au-delà, les journées d'un même commentaire ne s'affichent qu'au clic.
SHOWN_COMMENT_DAYS_MAX = 7
NO_FILE_MESSAGE = "Aucun fichier n'est choisi."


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
    groups, measures = list_groups(connection), list_measures(connection)
    return render_template(
        "measures.html",
        groups=groups,
        measures=measures,
        measure_labels=label_measures(groups, measures),
        value_type_labels=VALUE_TYPE_LABELS,
        group_name=group_name,
        group_error=group_error,
        measure_input=measure_input,
        measure_errors=measure_errors or {},
        # Ajoutés à l'adresse par les deux pages de suppression.
        deleted_measure=request.args.get("deleted_measure"),
        deleted_group=request.args.get("deleted_group"),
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


def list_weighted_ids(connection: sqlite3.Connection, weight_id: int) -> list[int]:
    choices = list_summary_choices(connection)
    return [id for id, choice in choices.items() if choice["weight_id"] == weight_id]


def render_measure_deletion(
    connection: sqlite3.Connection, measure_id: int, has_changed: bool = False
) -> tuple[str, HTTPStatus]:
    labels = label_measures(list_groups(connection), list_measures(connection))
    days = list_measure_values(connection, measure_id).keys()
    page = render_template(
        "measure_deletion.html",
        measure_id=measure_id,
        label=labels.get(measure_id),
        weighted_labels=[
            labels[id] for id in list_weighted_ids(connection, measure_id)
        ],
        loss=describe_loss(days),
        value_count=len(days),
        button_label=label_measure_deletion(len(days)),
        has_changed=has_changed,
    )
    return page, HTTPStatus.OK if measure_id in labels else HTTPStatus.NOT_FOUND


def show_measure_deletion(
    database_path: Path, measure_id: int
) -> tuple[str, HTTPStatus]:
    with closing(connect(database_path)) as connection:
        return render_measure_deletion(connection, measure_id)


def submit_measure_deletion(
    database_path: Path, measure_id: int
) -> Response | tuple[str, HTTPStatus]:
    """Ne supprime que ce que la confirmation a montré : cette mesure et ces valeurs."""
    # Un nom importé peut avoir deux lignes, que le navigateur sépare par « \r\n ».
    shown_label = request.form.get("label", "").replace("\r\n", "\n")
    value_count = request.form.get("value_count", type=int)
    with closing(connect(database_path)) as connection:
        labels = label_measures(list_groups(connection), list_measures(connection))
        if measure_id not in labels:
            return render_measure_deletion(connection, measure_id)
        if value_count is None or shown_label != labels[measure_id]:
            page, _ = render_measure_deletion(connection, measure_id, has_changed=True)
            return page, HTTPStatus.CONFLICT
        try:
            delete_measure(connection, measure_id, value_count)
        except (ValuesChangedError, WeightInUseError):
            page, _ = render_measure_deletion(connection, measure_id, has_changed=True)
            return page, HTTPStatus.CONFLICT
    url = url_for("show_measures", deleted_measure=shown_label)
    return redirect(url, HTTPStatus.SEE_OTHER)


def render_group_deletion(
    connection: sqlite3.Connection, group_id: int, has_changed: bool = False
) -> tuple[str, HTTPStatus]:
    names = {group["id"]: group["name"] for group in list_groups(connection)}
    page = render_template(
        "group_deletion.html",
        group_id=group_id,
        name=names.get(group_id),
        has_measures=any(
            measure["group_id"] == group_id for measure in list_measures(connection)
        ),
        has_changed=has_changed,
    )
    return page, HTTPStatus.OK if group_id in names else HTTPStatus.NOT_FOUND


def show_group_deletion(database_path: Path, group_id: int) -> tuple[str, HTTPStatus]:
    with closing(connect(database_path)) as connection:
        return render_group_deletion(connection, group_id)


def submit_group_deletion(
    database_path: Path, group_id: int
) -> Response | tuple[str, HTTPStatus]:
    shown_name = request.form.get("name", "").replace("\r\n", "\n")
    with closing(connect(database_path)) as connection:
        names = {group["id"]: group["name"] for group in list_groups(connection)}
        if group_id not in names:
            return render_group_deletion(connection, group_id)
        if shown_name != names[group_id]:
            page, _ = render_group_deletion(connection, group_id, has_changed=True)
            return page, HTTPStatus.CONFLICT
        try:
            delete_group(connection, group_id)
        except GroupNotEmptyError:
            page, _ = render_group_deletion(connection, group_id)
            return page, HTTPStatus.CONFLICT
    url = url_for("show_measures", deleted_group=shown_name)
    return redirect(url, HTTPStatus.SEE_OTHER)


def add_missing[Value](
    received: Mapping[int, Value], saved: Mapping[int, Value]
) -> dict[int, Value]:
    """Garde l'ordre reçu, et place à la fin ce que la page n'a pas envoyé.

    Un élément créé depuis l'ouverture de la page garde ainsi ses réglages.
    """
    return dict(received) | {
        id: value for id, value in saved.items() if id not in received
    }


def render_measure_settings(
    connection: sqlite3.Connection,
    group_names: Mapping[int, str] | None = None,
    inputs: Mapping[int, SettingsInput] | None = None,
    errors: Mapping[str, str] | None = None,
) -> str:
    groups, measures = list_groups(connection), list_measures(connection)
    tracked_ids = {measure["id"] for measure in list_tracked_measures(connection)}
    groups_by_id = {group["id"]: group for group in groups}
    measures_by_id = {measure["id"]: measure for measure in measures}
    shown_names = add_missing(
        group_names or {}, {id: group["name"] for id, group in groups_by_id.items()}
    )
    shown_inputs = add_missing(
        inputs or {},
        {
            id: make_settings_input(measure, id in tracked_ids)
            for id, measure in measures_by_id.items()
        },
    )
    return render_template(
        "measure_settings.html",
        groups=[groups_by_id[id] for id in shown_names],
        measures=[measures_by_id[id] for id in shown_inputs],
        measure_labels=label_measures(groups, measures),
        value_type_labels=VALUE_TYPE_LABELS,
        group_names=shown_names,
        settings=shown_inputs,
        errors=errors or {},
        # Ajouté à l'adresse par `submit_measure_settings`.
        is_saved="saved" in request.args,
    )


def show_measure_settings(database_path: Path) -> str:
    with closing(connect(database_path)) as connection:
        return render_measure_settings(connection)


def submit_measure_settings(database_path: Path) -> Response | tuple[str, HTTPStatus]:
    with closing(connect(database_path)) as connection:
        groups, measures = list_groups(connection), list_measures(connection)
        group_names = read_group_names(request.form, groups)
        inputs = read_settings_inputs(request.form, measures)
        errors = check_group_names(group_names, groups) | check_settings_inputs(
            inputs, measures, groups
        )
        if errors:
            page = render_measure_settings(connection, group_names, inputs, errors)
            return page, HTTPStatus.UNPROCESSABLE_ENTITY
        update_measure_settings(
            connection,
            {id: name.strip() for id, name in group_names.items()},
            parse_settings_inputs(inputs),
        )
    return redirect(url_for("show_measure_settings", saved=1), HTTPStatus.SEE_OTHER)


def list_number_measures(connection: sqlite3.Connection) -> list[Measure]:
    return [
        measure
        for measure in list_measures(connection)
        if measure["value_type"] == "number"
    ]


def render_summary_choices(
    connection: sqlite3.Connection,
    inputs: Mapping[int, SummaryInput] | None = None,
    errors: Mapping[int, str] | None = None,
) -> str:
    groups = list_groups(connection)
    measures = list_number_measures(connection)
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


def label_automatic_numbers(
    connection: sqlite3.Connection, thresholds: Mapping[int, Thresholds]
) -> dict[int, dict[ThresholdPosition, str]]:
    values = list_number_values(connection)
    numbers = {
        id: find_automatic_numbers(values.get(id, []), fixed)
        for id, fixed in thresholds.items()
    }
    return {
        id: {
            position: format_automatic_number(automatic[position])
            for position in COLOR_THRESHOLDS.values()
        }
        for id, automatic in numbers.items()
    }


def render_color_choices(
    connection: sqlite3.Connection,
    inputs: Mapping[int, ColorInput] | None = None,
    errors: Mapping[str, str] | None = None,
) -> str:
    groups = list_groups(connection)
    measures = list_number_measures(connection)
    thresholds = list_thresholds(connection)
    saved_inputs = {
        id: make_color_input(choice, thresholds[id])
        for id, choice in list_color_choices(connection).items()
    }
    return render_template(
        "color_choices.html",
        groups=groups,
        measures=measures,
        measure_labels=label_measures(groups, measures),
        position_labels=COLOR_POSITION_LABELS,
        threshold_positions=COLOR_THRESHOLDS,
        # Après un refus, ce sont encore ceux des réglages enregistrés.
        automatic_labels=label_automatic_numbers(connection, thresholds),
        color_labels=COLOR_LABELS,
        # Une mesure créée depuis l'ouverture de la page garde ses réglages.
        choices=saved_inputs | dict(inputs or {}),
        errors=errors or {},
        # Ajouté à l'adresse par `submit_color_choices`.
        is_saved="saved" in request.args,
    )


def show_color_choices(database_path: Path) -> str:
    with closing(connect(database_path)) as connection:
        return render_color_choices(connection)


def submit_color_choices(database_path: Path) -> Response | tuple[str, HTTPStatus]:
    with closing(connect(database_path)) as connection:
        measures = list_number_measures(connection)
        inputs = read_color_inputs(request.form, measures)
        labels = label_measures(list_groups(connection), measures)
        errors = check_color_inputs(inputs, labels)
        if errors:
            page = render_color_choices(connection, inputs, errors)
            return page, HTTPStatus.UNPROCESSABLE_ENTITY
        update_color_choices(
            connection, parse_color_inputs(inputs), parse_threshold_inputs(inputs)
        )
    return redirect(url_for("show_color_choices", saved=1), HTTPStatus.SEE_OTHER)


def list_week_years(mondays: Sequence[date]) -> list[int]:
    """Rend chaque année ISO une fois, dans l'ordre des semaines."""
    return list(dict.fromkeys(monday.isocalendar().year for monday in mondays))


def list_shown_results(
    connection: sqlite3.Connection, period_type: PeriodType, periods: Sequence[date]
) -> dict[tuple[date, int], PeriodResults]:
    """Ne calcule que les résultats affichés. La période la plus récente est en tête."""
    if not periods:
        return {}
    last_day = find_period_end(period_type, periods[0])
    return list_period_results(connection, period_type, periods[-1], last_day)


def list_value_scales(connection: sqlite3.Connection) -> dict[int, Scale]:
    """Se sert de tout l'historique, pour qu'un nombre ait la même nuance partout."""
    thresholds = list_thresholds(connection)
    return {
        id: make_value_scale(values, thresholds[id])
        for id, values in list_colored_values(connection).items()
    }


def read_summary_shading(
    connection: sqlite3.Connection, measures: Sequence[Measure]
) -> SummaryShading:
    return {
        "colors": list_color_choices(connection),
        "value_scales": list_value_scales(connection),
        "change_scales": make_change_scales(list_change_ranges(connection), measures),
    }


def show_summaries(
    database_path: Path,
    read_today: Callable[[], date],
    period_type: PeriodType,
    year: int | None = None,
) -> str:
    """Limite les semaines à une année, car toutes feraient une page trop lente."""
    with closing(connect(database_path)) as connection:
        measures = list_measures(connection)
        headings = make_headings(
            list_groups(connection), measures, list_summary_choices(connection)
        )
        periods = list_periods(connection, period_type)
        years = list_week_years(periods) if period_type == "week" else []
        shown_year = years[0] if year is None and years else year
        if period_type == "week":
            periods = [day for day in periods if day.isocalendar().year == shown_year]
        results = list_shown_results(connection, period_type, periods)
        shading = read_summary_shading(connection, measures)
        comments = gather_period_comments(period_type, list_day_comments(connection))
        rows = make_rows(
            period_type, periods, headings, results, shading, comments, read_today()
        )
    return render_template(
        "summaries.html",
        period_type=period_type,
        period_type_labels=PERIOD_TYPE_LABELS,
        years=years,
        shown_year=shown_year,
        result_labels=RESULT_LABELS,
        category_labels=COMMENT_CATEGORY_LABELS,
        shown_days_max=SHOWN_COMMENT_DAYS_MAX,
        headings=headings,
        rows=rows,
    )


def show_day_values(database_path: Path, year: int | None = None) -> str:
    """Se limite à une année, car toutes les journées feraient trop de lignes."""
    with closing(connect(database_path)) as connection:
        headings = make_day_headings(list_groups(connection), list_measures(connection))
        years = [start_day.year for start_day in list_periods(connection, "year")]
        shown_year = years[0] if year is None and years else year
        # Écarte aussi une année que Python ne sait pas représenter, comme 0.
        days = list_year_values(connection, shown_year) if shown_year in years else {}
        rows = make_day_rows(
            headings,
            days,
            list_value_scales(connection),
            list_color_choices(connection),
            list_day_comments(connection),
        )
    return render_template(
        "day_values.html",
        period_type_labels=PERIOD_TYPE_LABELS,
        years=years,
        shown_year=shown_year,
        category_labels=COMMENT_CATEGORY_LABELS,
        headings=headings,
        rows=rows,
    )


def read_choice[Option: int | str](
    name: str, options: Collection[Option]
) -> Option | None:
    """Lit un choix dans l'adresse. `None` veut dire qu'il n'y figure pas."""
    text = request.args.get(name)
    if text is None:
        return None
    choice = next((option for option in options if str(option) == text), None)
    if choice is None:
        abort(404, "Un choix de cette adresse n'existe pas.")
    return choice


def read_date_range(first_day: date, today: date) -> tuple[str, str]:
    """Lit les dates telles que tapées. Un raccourci l'emporte sur elles."""
    shortcut = read_choice("shortcut", SHORTCUT_LABELS)
    start = find_shortcut_start(shortcut or "year", first_day, today).isoformat()
    end = today.isoformat()
    if shortcut is not None:
        return start, end
    return request.args.get("start", start), request.args.get("end", end)


def list_points(
    connection: sqlite3.Connection,
    measure: Measure,
    span: PointSpan,
    summary_type: SummaryType,
    start: date,
    end: date,
    today: date,
) -> list[Point]:
    if span == "day":
        values = {
            day: value
            for day, value in list_measure_values(connection, measure["id"]).items()
            if not isinstance(value, str)
        }
        return make_day_points(values, start, end)
    results = list_period_results(connection, span)
    return make_period_points(
        span,
        summary_type,
        # La base impose des décimales à toute mesure de type nombre.
        cast(int, measure["decimals"]),
        pick_period_values(results, measure["id"], summary_type),
        start,
        end,
        today,
    )


def show_evolution(
    database_path: Path, read_today: Callable[[], date]
) -> tuple[str, HTTPStatus]:
    today = read_today()
    with closing(connect(database_path)) as connection:
        measures = {
            measure["id"]: measure for measure in list_number_measures(connection)
        }
        if not measures:
            return render_template("evolution.html", measure=None), HTTPStatus.OK
        labels = label_measures(list_groups(connection), list(measures.values()))
        measure = measures[read_choice("measure", labels) or next(iter(labels))]
        span = read_choice("span", POINT_SPAN_LABELS) or "month"
        asked_type = read_choice("summary", RESULT_LABELS)
        summary_choice = list_summary_choices(connection)[measure["id"]]
        summary_type = choose_summary_type(summary_choice, asked_type)
        first_day = min(list_days(connection), default=today)
        start_text, end_text = read_date_range(first_day, today)
        start, end = parse_day(start_text), parse_day(end_text)
        errors = check_date_range(start_text, end_text)
        points: list[Point] = []
        if start and end and not errors:
            # Une date très éloignée donnerait des centaines de milliers de jours vides.
            shown_days = max(start, first_day), min(end, today)
            points = list_points(
                connection, measure, span, summary_type, *shown_days, today
            )
    has_value = any(point["value"] is not None for point in points)
    page = render_template(
        "evolution.html",
        measure_labels=labels,
        measure=measure,
        span_labels=POINT_SPAN_LABELS,
        span=span,
        summary_labels=label_available_types(summary_choice),
        summary_type=summary_type,
        asked_type=asked_type,
        shortcut_labels=SHORTCUT_LABELS,
        start_text=start_text,
        end_text=end_text,
        errors=errors,
        start_label=start and format_day(start),
        end_label=end and format_day(end),
        chart=make_chart(points) if has_value else None,
        width=WIDTH,
        height=HEIGHT,
        right=WIDTH - MARGIN_RIGHT,
        bottom=HEIGHT - MARGIN_BOTTOM,
    )
    return page, HTTPStatus.UNPROCESSABLE_ENTITY if errors else HTTPStatus.OK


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
    values = format_values(entry["values"])
    comments = {
        category: "\n".join(texts) for category, texts in entry["comments"].items()
    }
    shown_ids = {measure["id"] for measure in list_tracked_measures(connection)}
    if day_input is not None:
        # Une mesure qui n'est plus suivie depuis l'ouverture du formulaire garde
        # son champ : sans lui, la valeur tapée serait perdue à l'envoi suivant.
        shown_ids |= day_input["values"].keys()
        # Une mesure créée depuis l'ouverture du formulaire garde sa valeur
        # enregistrée : un champ vide l'effacerait à l'envoi suivant.
        values, comments = values | day_input["values"], day_input["comments"]
    return render_template(
        "day.html",
        day=day,
        day_label=format_day(day),
        today=today,
        previous_day=day - timedelta(days=1) if day > date.min else None,
        next_day=day + timedelta(days=1) if day < today else None,
        groups=list_groups(connection),
        measures=[
            measure
            for measure in list_measures(connection)
            if measure["id"] in shown_ids
        ],
        values=values,
        comment_labels=COMMENT_CATEGORY_LABELS,
        comments=comments,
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
        # Suivie ou non, une mesure n'est enregistrée que si son champ est envoyé.
        measures = list_measures(connection)
        day_input = read_day_input(request.form, measures)
        errors = check_day_input(day_input, measures)
        if errors:
            page = render_day(connection, day, today, day_input, errors)
            return page, HTTPStatus.UNPROCESSABLE_ENTITY
        update_daily_entry(connection, day, parse_day_input(day_input, measures))
    return redirect(url_for("show_day", day_text=day, saved=1), HTTPStatus.SEE_OTHER)


class ImportOutcome(TypedDict):
    """Ce que la page dit d'un import réussi, quel que soit le fichier."""

    # Nombre d'ajouts, par libellé.
    additions: dict[str, int]
    rejections: list[ImportRejection]
    # Colonnes du fichier qui n'ont pas de mesure, puis l'inverse.
    unused_columns: list[str]
    missing_columns: list[str]


def render_import(
    connection: sqlite3.Connection,
    outcome: ImportOutcome | None = None,
    errors: Mapping[str, str] | None = None,
    weather_input: Mapping[WeatherColumn, str] | None = None,
) -> str:
    saved_input = make_weather_input(list_weather_measures(connection))
    return render_template(
        "import.html",
        outcome=outcome,
        errors=errors or {},
        sheet_name=DAY_SHEET,
        measure_labels=label_measures(
            list_groups(connection), list_number_measures(connection)
        ),
        weather_labels=WEATHER_LABELS,
        weather_titles=WEATHER_TITLES,
        weather_input=saved_input if weather_input is None else weather_input,
    )


def render_import_failure(error: sqlite3.Error) -> tuple[str, HTTPStatus]:
    """N'affiche aucun formulaire : la base ne peut peut-être même plus être lue."""
    current_app.logger.exception("L'import a échoué.")
    message = f"Rien n'a été importé. La base a refusé l'enregistrement : {error}."
    return (
        render_template("import_failure.html", message=message),
        HTTPStatus.INTERNAL_SERVER_ERROR,
    )


def show_import(database_path: Path) -> str:
    with closing(connect(database_path)) as connection:
        return render_import(connection)


def read_file() -> IO[bytes] | None:
    file = request.files.get("file")
    # Le navigateur envoie un fichier sans nom quand aucun n'est choisi.
    return file.stream if file is not None and file.filename else None


def refuse_import(
    connection: sqlite3.Connection,
    errors: Mapping[str, str],
    weather_input: Mapping[WeatherColumn, str] | None = None,
) -> tuple[str, HTTPStatus]:
    page = render_import(connection, None, errors, weather_input)
    return page, HTTPStatus.UNPROCESSABLE_ENTITY


def import_spreadsheet(
    connection: sqlite3.Connection, file: IO[bytes], today: date
) -> ImportOutcome:
    sheet = read_sheets(file, [DAY_SHEET])[DAY_SHEET]
    report = import_history(connection, parse_history(sheet, today))
    return {
        "additions": {
            "Groupes": report["groups"],
            "Mesures": report["measures"],
            "Journées": report["days"],
            "Valeurs": report["values"],
            "Commentaires": report["comments"],
        },
        "rejections": report["rejections"],
        "unused_columns": [],
        "missing_columns": [],
    }


def submit_import(
    database_path: Path, read_today: Callable[[], date]
) -> str | tuple[str, HTTPStatus]:
    """Répond sans redirection, car le compte rendu n'est conservé nulle part.

    Recharger la page renvoie le fichier, ce qui n'ajoute rien de plus.
    """
    file = read_file()
    try:
        with closing(connect(database_path)) as connection:
            if file is None:
                return refuse_import(connection, {"file": NO_FILE_MESSAGE})
            try:
                outcome = import_spreadsheet(connection, file, read_today())
            except SpreadsheetError as error:
                message = f"Rien n'a été importé. {error}"
                return refuse_import(connection, {"file": message})
            return render_import(connection, outcome)
    except sqlite3.Error as error:
        return render_import_failure(error)


def import_weather_file(
    connection: sqlite3.Connection,
    file: IO[bytes],
    measure_ids: Mapping[WeatherColumn, int],
    today: date,
) -> ImportOutcome:
    table = read_weather_table(file)
    match = match_columns(table["titles"], measure_ids)
    weather = parse_weather(table, match["indexes"], today)
    report = import_weather(connection, weather, measure_ids)
    return {
        "additions": {"Journées": report["days"], "Valeurs": report["values"]},
        "rejections": report["rejections"],
        "unused_columns": match["unused"],
        "missing_columns": [WEATHER_TITLES[name] for name in match["missing"]],
    }


def submit_weather(
    database_path: Path, read_today: Callable[[], date]
) -> str | tuple[str, HTTPStatus]:
    """Répond sans redirection, pour la même raison que `submit_import`."""
    file = read_file()
    weather_input = read_weather_input(request.form)
    try:
        with closing(connect(database_path)) as connection:
            number_ids = [measure["id"] for measure in list_number_measures(connection)]
            errors: dict[str, str] = {**check_weather_input(weather_input, number_ids)}
            if file is None:
                errors["weather-file"] = NO_FILE_MESSAGE
            if file is None or errors:
                return refuse_import(connection, errors, weather_input)
            measure_ids = parse_weather_input(weather_input)
            try:
                outcome = import_weather_file(
                    connection, file, measure_ids, read_today()
                )
            except WeatherFileError as error:
                message = f"Rien n'a été importé. {error}"
                return refuse_import(
                    connection, {"weather-file": message}, weather_input
                )
            return render_import(connection, outcome)
    except sqlite3.Error as error:
        return render_import_failure(error)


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
        "/measure-settings",
        "show_measure_settings",
        partial(show_measure_settings, database_path),
    )
    app.add_url_rule(
        "/measure-settings",
        "submit_measure_settings",
        partial(submit_measure_settings, database_path),
        methods=["POST"],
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
        "/color-choices",
        "show_color_choices",
        partial(show_color_choices, database_path),
    )
    app.add_url_rule(
        "/color-choices",
        "submit_color_choices",
        partial(submit_color_choices, database_path),
        methods=["POST"],
    )
    # Flask exige la même fonction pour les deux adresses d'une page.
    show_periods = partial(show_summaries, database_path, read_today)
    app.add_url_rule(
        "/summaries/<any(week, month, year):period_type>",
        "show_summaries",
        show_periods,
    )
    app.add_url_rule(
        "/summaries/week/<int:year>",
        "show_summaries",
        show_periods,
        defaults={"period_type": "week"},
    )
    show_values = partial(show_day_values, database_path)
    app.add_url_rule("/summaries/day", "show_day_values", show_values)
    app.add_url_rule("/summaries/day/<int:year>", "show_day_values", show_values)
    app.add_url_rule(
        "/evolution",
        "show_evolution",
        partial(show_evolution, database_path, read_today),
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
    app.add_url_rule("/import", "show_import", partial(show_import, database_path))
    app.add_url_rule(
        "/import",
        "submit_import",
        partial(submit_import, database_path, read_today),
        methods=["POST"],
    )
    app.add_url_rule(
        "/import/weather",
        "submit_weather",
        partial(submit_weather, database_path, read_today),
        methods=["POST"],
    )
    app.add_url_rule(
        "/measures",
        "submit_measure",
        partial(submit_measure, database_path),
        methods=["POST"],
    )
    app.add_url_rule(
        "/measures/<int:measure_id>/deletion",
        "show_measure_deletion",
        partial(show_measure_deletion, database_path),
    )
    app.add_url_rule(
        "/measures/<int:measure_id>/deletion",
        "submit_measure_deletion",
        partial(submit_measure_deletion, database_path),
        methods=["POST"],
    )
    app.add_url_rule(
        "/measure-groups",
        "submit_group",
        partial(submit_group, database_path),
        methods=["POST"],
    )
    app.add_url_rule(
        "/measure-groups/<int:group_id>/deletion",
        "show_group_deletion",
        partial(show_group_deletion, database_path),
    )
    app.add_url_rule(
        "/measure-groups/<int:group_id>/deletion",
        "submit_group_deletion",
        partial(submit_group_deletion, database_path),
        methods=["POST"],
    )
    return app
