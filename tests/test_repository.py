import sqlite3
from collections.abc import Sequence
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path
from typing import cast

import pytest

from vidimost.database import connect
from vidimost.open_meteo import WEATHER_TITLES
from vidimost.repository import (
    ColorChoice,
    CommentCategory,
    DailyEntryUpdate,
    DayComments,
    GroupNotEmptyError,
    MeasureSettings,
    NameTakenError,
    NewMeasure,
    PeriodResults,
    PeriodType,
    SummaryChoice,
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
    list_groups,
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
    replace_weather_measures,
    update_color_choices,
    update_daily_entry,
    update_measure_settings,
    update_summary_choices,
)

NO_COMMENTS: DayComments = {"positive": [], "negative": []}


def test_list_groups_follows_position(database_path: Path) -> None:
    with closing(connect(database_path)) as connection:
        _ = connection.execute(
            """
            INSERT INTO measure_group (id, name, position)
            VALUES (1, 'sport', 2), (2, 'météo', 1)
            """
        )
        assert list_groups(connection) == [
            {"id": 2, "name": "météo"},
            {"id": 1, "name": "sport"},
        ]


def make_measure(group_id: int, name: str) -> NewMeasure:
    return {
        "group_id": group_id,
        "name": name,
        "value_type": "number",
        "unit": "km",
        "decimals": 2,
    }


def test_create_group_places_it_last(database_path: Path) -> None:
    with closing(connect(database_path)) as connection:
        _ = connection.execute(
            "INSERT INTO measure_group (name, position) VALUES ('sport', 7)"
        )
        create_group(connection, "météo")
        create_group(connection, "Sport")
    with closing(connect(database_path)) as connection:
        names = [group["name"] for group in list_groups(connection)]
    assert names == ["sport", "météo", "Sport"]


def test_create_group_refuses_name_already_taken(database_path: Path) -> None:
    with closing(connect(database_path)) as connection:
        create_group(connection, "météo")
        with pytest.raises(NameTakenError):
            create_group(connection, "météo")
        assert len(list_groups(connection)) == 1


def test_list_measures_follows_position(database_path: Path) -> None:
    with closing(connect(database_path)) as connection:
        _ = connection.executescript(
            """
            INSERT INTO measure_group (id, name, position) VALUES (1, 'météo', 1);
            INSERT INTO measure
                (id, group_id, name, position, value_type, unit, decimals)
            VALUES
                (1, 1, 'ciel', 2, 'text', NULL, NULL),
                (2, 1, 'température', 1, 'number', '°C', 1);
            """
        )
        assert list_measures(connection) == [
            {
                "id": 2,
                "group_id": 1,
                "name": "température",
                "value_type": "number",
                "unit": "°C",
                "decimals": 1,
            },
            {
                "id": 1,
                "group_id": 1,
                "name": "ciel",
                "value_type": "text",
                "unit": None,
                "decimals": None,
            },
        ]


def test_create_measure_places_it_last_in_its_group(database_path: Path) -> None:
    with closing(connect(database_path)) as connection:
        create_group(connection, "sport")
        create_group(connection, "jeux")
        create_measure(connection, make_measure(1, "vélo"))
        create_measure(connection, make_measure(1, "marche"))
        create_measure(connection, make_measure(2, "marche"))
    with closing(connect(database_path)) as connection:
        rows = connection.execute(
            "SELECT group_id, name, position, is_tracked FROM measure ORDER BY id"
        )
        assert [tuple(row) for row in cast(list[sqlite3.Row], rows.fetchall())] == [
            (1, "vélo", 1, 1),
            (1, "marche", 2, 1),
            (2, "marche", 1, 1),
        ]
        assert list_measures(connection)[0] == {"id": 1, **make_measure(1, "vélo")}


def test_create_measure_refuses_name_taken_in_its_group(database_path: Path) -> None:
    with closing(connect(database_path)) as connection:
        create_group(connection, "sport")
        create_measure(connection, make_measure(1, "vélo"))
        with pytest.raises(NameTakenError):
            create_measure(connection, make_measure(1, "vélo"))
        assert len(list_measures(connection)) == 1


def test_create_measure_does_not_hide_other_errors(database_path: Path) -> None:
    with (
        closing(connect(database_path)) as connection,
        pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"),
    ):
        create_measure(connection, make_measure(1, "vélo"))


@pytest.fixture
def filled_connection(connection: sqlite3.Connection) -> sqlite3.Connection:
    _ = connection.executescript(
        """
        INSERT INTO measure_group (id, name, position) VALUES (1, 'météo', 1);
        INSERT INTO measure
            (id, group_id, name, position, is_tracked, value_type, decimals)
        VALUES
            (1, 1, 'température', 2, 1, 'number', 1),
            (2, 1, 'ciel', 1, 1, 'text', NULL),
            (3, 1, 'pluie', 3, 0, 'number', 1);
        INSERT INTO daily_entry (day) VALUES ('2026-03-14'), ('2026-03-15');
        INSERT INTO daily_comment (day, category, comment, position)
        VALUES
            ('2026-03-14', 'positive', 'soleil', 2),
            ('2026-03-14', 'positive', 'marche', 1),
            ('2026-03-14', 'negative', 'soleil', 1);
        INSERT INTO daily_value (measure_id, value_type, day, number_value, text_value)
        VALUES
            (1, 'number', '2026-03-14', 0, NULL),
            (2, 'text', '2026-03-14', NULL, '12'),
            (1, 'number', '2026-03-15', 7.5, NULL);
        """
    )
    return connection


def test_list_tracked_measures_follows_position(
    filled_connection: sqlite3.Connection,
) -> None:
    names = [measure["name"] for measure in list_tracked_measures(filled_connection)]
    assert names == ["ciel", "température"]


def test_read_daily_entry_keeps_types_zero_and_comment_order(
    filled_connection: sqlite3.Connection,
) -> None:
    assert read_daily_entry(filled_connection, date(2026, 3, 14)) == {
        "values": {1: 0.0, 2: "12"},
        "comments": {"positive": ["marche", "soleil"], "negative": ["soleil"]},
    }


def test_read_daily_entry_without_comment_or_without_entry(
    filled_connection: sqlite3.Connection,
) -> None:
    assert read_daily_entry(filled_connection, date(2026, 3, 15)) == {
        "values": {1: 7.5},
        "comments": NO_COMMENTS,
    }
    assert read_daily_entry(filled_connection, date(2026, 3, 16)) == {
        "values": {},
        "comments": NO_COMMENTS,
    }


def count_entries(connection: sqlite3.Connection) -> int:
    rows = connection.execute("SELECT day FROM daily_entry").fetchall()
    return len(cast(list[sqlite3.Row], rows))


def test_update_daily_entry_creates_the_day(
    filled_connection: sqlite3.Connection,
) -> None:
    day = date(2026, 3, 16)
    comments: DayComments = {"positive": ["repos", "mer"], "negative": ["pluie"]}
    update_daily_entry(
        filled_connection, day, {"values": {1: 0.0, 2: None}, "comments": comments}
    )
    assert read_daily_entry(filled_connection, day) == {
        "values": {1: 0.0},
        "comments": comments,
    }


def test_update_daily_entry_corrects_and_erases(
    filled_connection: sqlite3.Connection,
) -> None:
    day, other_day = date(2026, 3, 14), date(2026, 3, 15)
    other_entry = read_daily_entry(filled_connection, other_day)
    update_daily_entry(
        filled_connection, day, {"values": {1: -2.5, 2: None}, "comments": NO_COMMENTS}
    )
    assert read_daily_entry(filled_connection, day) == {
        "values": {1: -2.5},
        "comments": NO_COMMENTS,
    }
    assert read_daily_entry(filled_connection, other_day) == other_entry


def test_update_daily_entry_removes_an_emptied_day(
    filled_connection: sqlite3.Connection,
) -> None:
    before = count_entries(filled_connection)
    empty: DailyEntryUpdate = {"values": {1: None, 2: None}, "comments": NO_COMMENTS}
    update_daily_entry(filled_connection, date(2026, 3, 14), empty)
    assert count_entries(filled_connection) == before - 1
    update_daily_entry(filled_connection, date(2026, 3, 16), empty)
    assert count_entries(filled_connection) == before - 1


@pytest.mark.parametrize("category", ["positive", "negative"])
def test_update_daily_entry_keeps_a_day_with_a_single_comment(
    filled_connection: sqlite3.Connection, category: CommentCategory
) -> None:
    day = date(2026, 3, 14)
    comments: DayComments = {**NO_COMMENTS, category: ["repos"]}
    entry: DailyEntryUpdate = {"values": {1: None, 2: None}, "comments": comments}
    update_daily_entry(filled_connection, day, entry)
    assert read_daily_entry(filled_connection, day) == {
        "values": {},
        "comments": comments,
    }


def test_update_daily_entry_changes_the_list_of_a_comment(
    filled_connection: sqlite3.Connection,
) -> None:
    day = date(2026, 3, 14)
    comments: DayComments = {"positive": ["soleil"], "negative": ["soleil", "marche"]}
    update_daily_entry(filled_connection, day, {"values": {}, "comments": comments})
    assert list_day_comments(filled_connection) == {day: comments}


@pytest.mark.parametrize(
    ("category", "comment", "position"),
    [
        *[("positive", "marche", 9), ("positive", "autre", 1), ("neutral", "autre", 9)],
        *[("positive", "", 9), ("positive", "a\nb", 9), ("positive", "a\rb", 9)],
        ("positive", "autre", 0),
    ],
)
def test_day_comment_refuses_what_the_model_forbids(
    filled_connection: sqlite3.Connection, category: str, comment: str, position: int
) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        _ = filled_connection.execute(
            """
            INSERT INTO daily_comment (day, category, comment, position)
            VALUES ('2026-03-14', ?, ?, ?)
            """,
            (category, comment, position),
        )


def test_update_daily_entry_keeps_values_it_does_not_mention(
    filled_connection: sqlite3.Connection,
) -> None:
    day = date(2026, 3, 14)
    update_daily_entry(
        filled_connection, day, {"values": {1: None}, "comments": NO_COMMENTS}
    )
    assert read_daily_entry(filled_connection, day) == {
        "values": {2: "12"},
        "comments": NO_COMMENTS,
    }


def test_update_daily_entry_saves_all_or_nothing(
    filled_connection: sqlite3.Connection,
) -> None:
    day = date(2026, 3, 14)
    before = read_daily_entry(filled_connection, day)
    # La mesure 2 attend un texte : la base refuse le nombre.
    with pytest.raises(sqlite3.IntegrityError):
        update_daily_entry(
            filled_connection,
            day,
            {
                "values": {1: 5.0, 2: 5.0},
                "comments": {"positive": ["autre"], "negative": []},
            },
        )
    assert read_daily_entry(filled_connection, day) == before


def test_list_summary_choices_covers_every_number_measure(
    filled_connection: sqlite3.Connection,
) -> None:
    _ = filled_connection.executescript(
        """
        INSERT INTO measure_summary (measure_id, summary_type)
        VALUES (1, 'mean'), (1, 'change'), (1, 'weighted_mean');
        UPDATE measure SET weight_id = 3 WHERE id = 1;
        """
    )
    assert list_summary_choices(filled_connection) == {
        1: {"summary_types": {"mean", "change"}, "weight_id": 3},
        3: {"summary_types": set(), "weight_id": None},
    }


def list_weighted_means(connection: sqlite3.Connection) -> list[int]:
    """Lit la base directement, car `list_summary_choices` déduit ce résumé du poids."""
    rows = cast(
        list[tuple[int]],
        connection.execute(
            """
            SELECT measure_id FROM measure_summary
            WHERE summary_type = 'weighted_mean' ORDER BY measure_id
            """
        ).fetchall(),
    )
    return [measure_id for (measure_id,) in rows]


def test_update_summary_choices_adds_then_removes(
    filled_connection: sqlite3.Connection,
) -> None:
    day = date(2026, 3, 14)
    entry = read_daily_entry(filled_connection, day)
    # Les deux mesures se servent de poids l'une à l'autre.
    choices: dict[int, SummaryChoice] = {
        1: {"summary_types": {"mean", "min"}, "weight_id": 3},
        3: {"summary_types": {"max", "change"}, "weight_id": 1},
    }
    update_summary_choices(filled_connection, choices)
    assert list_summary_choices(filled_connection) == choices
    assert list_weighted_means(filled_connection) == [1, 3]

    choices = {
        1: {"summary_types": {"min"}, "weight_id": None},
        3: {"summary_types": set(), "weight_id": None},
    }
    update_summary_choices(filled_connection, choices)
    assert list_summary_choices(filled_connection) == choices
    assert list_weighted_means(filled_connection) == []
    assert read_daily_entry(filled_connection, day) == entry


def test_update_summary_choices_keeps_those_it_does_not_mention(
    filled_connection: sqlite3.Connection,
) -> None:
    choice: SummaryChoice = {"summary_types": {"mean"}, "weight_id": 1}
    update_summary_choices(filled_connection, {3: choice})
    update_summary_choices(
        filled_connection, {1: {"summary_types": {"max"}, "weight_id": None}}
    )
    assert list_summary_choices(filled_connection)[3] == choice
    assert list_weighted_means(filled_connection) == [3]


def test_update_summary_choices_saves_all_or_nothing(
    filled_connection: sqlite3.Connection,
) -> None:
    update_summary_choices(
        filled_connection, {1: {"summary_types": {"mean"}, "weight_id": 3}}
    )
    before = list_summary_choices(filled_connection)
    # La mesure 2 est un texte : la base refuse de lui donner un résumé.
    with pytest.raises(sqlite3.IntegrityError):
        update_summary_choices(
            filled_connection,
            {
                1: {"summary_types": {"max"}, "weight_id": None},
                2: {"summary_types": {"mean"}, "weight_id": None},
            },
        )
    assert list_summary_choices(filled_connection) == before
    assert list_weighted_means(filled_connection) == [1]


@pytest.fixture
def settings_connection(connection: sqlite3.Connection) -> sqlite3.Connection:
    """Trois groupes. Les identifiants ne suivent pas l'ordre des pages."""
    _ = connection.executescript(
        """
        INSERT INTO measure_group (id, name, position)
        VALUES (1, 'sport', 2), (2, 'jeux', 1), (3, 'météo', 3);
        INSERT INTO measure
            (id, group_id, name, position, value_type, unit, decimals, weight_id,
             low_threshold, high_threshold, low_color, high_color)
        VALUES
            (10, 1, 'pas', 1, 'number', 'km', 1, NULL, 4, 9, 'red', 'green'),
            (11, 1, 'score', 3, 'number', NULL, 0, 10, NULL, NULL, NULL, 'blue'),
            (12, 2, 'score', 2, 'number', NULL, 0, NULL, NULL, NULL, NULL, NULL),
            (13, 2, 'parties', 1, 'number', NULL, 0, NULL, NULL, NULL, NULL, NULL),
            (14, 3, 'ciel', 4, 'text', NULL, NULL, NULL, NULL, NULL, NULL, NULL);
        INSERT INTO measure_summary (measure_id, summary_type)
        VALUES (10, 'mean'), (11, 'weighted_mean');
        INSERT INTO daily_entry (day) VALUES ('2026-03-14');
        INSERT INTO daily_value
            (measure_id, value_type, day, number_value, text_value)
        VALUES
            (10, 'number', '2026-03-14', 7.25, NULL),
            (14, 'text', '2026-03-14', NULL, 'gris');
        """
    )
    return connection


def make_settings(
    group_id: int, name: str, decimals: int | None = 0
) -> MeasureSettings:
    return {
        "group_id": group_id,
        "name": name,
        "unit": None,
        "decimals": decimals,
        "is_tracked": True,
    }


def list_names(connection: sqlite3.Connection) -> dict[str, list[str]]:
    """Rend le nom des mesures de chaque groupe, dans l'ordre des pages."""
    measures = list_measures(connection)
    return {
        group["name"]: [
            measure["name"]
            for measure in measures
            if measure["group_id"] == group["id"]
        ]
        for group in list_groups(connection)
    }


def read_table(connection: sqlite3.Connection, query: str) -> list[tuple[object, ...]]:
    rows = cast(list[sqlite3.Row], connection.execute(query).fetchall())
    return [tuple(row) for row in rows]


def test_update_measure_settings_changes_only_the_settings(
    settings_connection: sqlite3.Connection,
) -> None:
    kept_queries = [
        "SELECT * FROM daily_value ORDER BY measure_id",
        "SELECT * FROM measure_summary ORDER BY measure_id",
        """
        SELECT id, value_type, weight_id, low_threshold, high_threshold, low_color,
            high_color
        FROM measure ORDER BY id
        """,
        """
        SELECT id, group_id, name, unit, decimals, is_tracked
        FROM measure WHERE id <> 10 ORDER BY id
        """,
        "SELECT id, name FROM measure_group WHERE id <> 1 ORDER BY id",
    ]
    before = [read_table(settings_connection, query) for query in kept_queries]
    settings: MeasureSettings = {
        "group_id": 1,
        "name": "marche",
        "unit": "m",
        "decimals": 3,
        "is_tracked": False,
    }
    update_measure_settings(settings_connection, {1: "activité"}, {10: settings})
    assert [read_table(settings_connection, query) for query in kept_queries] == before
    assert list_names(settings_connection)["activité"] == ["marche", "score"]
    query = "SELECT name, unit, decimals, is_tracked FROM measure WHERE id = 10"
    assert read_table(settings_connection, query) == [("marche", "m", 3, 0)]


def test_update_measure_settings_exchanges_names(
    settings_connection: sqlite3.Connection,
) -> None:
    update_measure_settings(
        settings_connection,
        {2: "sport", 1: "jeux"},
        # « pas » et « score » s'échangent ; « parties » prend un nom qui se libère.
        {
            13: make_settings(2, "score"),
            12: make_settings(2, "points"),
            10: make_settings(1, "score"),
            11: make_settings(1, "pas"),
        },
    )
    assert list_names(settings_connection) == {
        "sport": ["score", "points"],
        "jeux": ["score", "pas"],
        "météo": ["ciel"],
    }


def test_update_measure_settings_places_moved_measures_last(
    settings_connection: sqlite3.Connection,
) -> None:
    update_measure_settings(
        settings_connection,
        {},
        # « ciel », absente de la demande, reste devant celles qui arrivent. Entre
        # elles, celles-ci gardent l'ordre reçu, et non l'ordre enregistré.
        {
            10: make_settings(3, "pas"),
            13: make_settings(3, "parties"),
            12: make_settings(3, "score"),
            11: make_settings(1, "score"),
        },
    )
    assert list_names(settings_connection) == {
        "jeux": [],
        "sport": ["score"],
        "météo": ["ciel", "pas", "parties", "score"],
    }


def test_update_measure_settings_saves_the_received_order(
    settings_connection: sqlite3.Connection,
) -> None:
    _ = settings_connection.executescript(
        """
        INSERT INTO measure (id, group_id, name, position, value_type, decimals)
        VALUES (15, 1, 'durée', 3, 'number', 0), (16, 1, 'repos', 7, 'number', 0);
        """
    )
    # « score » et « durée » ont la même place, et il manque des places ailleurs.
    assert list_names(settings_connection)["sport"] == [
        *("pas", "score", "durée", "repos")
    ]
    update_measure_settings(
        settings_connection,
        # « jeux », absent de la demande, passe du début à la fin.
        {3: "météo", 1: "sport"},
        # « pas », absente de la demande, passe aussi du début à la fin.
        {
            16: make_settings(1, "repos"),
            15: make_settings(1, "durée"),
            11: make_settings(1, "score"),
        },
    )
    assert list(list_names(settings_connection).items()) == [
        ("météo", ["ciel"]),
        ("sport", ["repos", "durée", "score", "pas"]),
        ("jeux", ["parties", "score"]),
    ]
    query = "SELECT position FROM measure WHERE group_id = 1 ORDER BY position"
    assert read_table(settings_connection, query) == [(1,), (2,), (3,), (4,)]
    query = "SELECT position FROM measure_group ORDER BY position"
    assert read_table(settings_connection, query) == [(1,), (2,), (3,)]


def test_update_measure_settings_places_a_reordered_measure_last_in_its_new_group(
    settings_connection: sqlite3.Connection,
) -> None:
    """Sa place dans l'ancien groupe ne compte pas, même si elle y était première."""
    update_measure_settings(
        settings_connection,
        {},
        {
            11: make_settings(2, "points"),
            10: make_settings(1, "pas"),
            12: make_settings(2, "score"),
            13: make_settings(2, "parties"),
        },
    )
    assert list_names(settings_connection) == {
        "jeux": ["score", "parties", "points"],
        "sport": ["pas"],
        "météo": ["ciel"],
    }


def test_update_measure_settings_exchanges_groups(
    settings_connection: sqlite3.Connection,
) -> None:
    """Deux mesures du même nom peuvent prendre chacune la place de l'autre."""
    update_measure_settings(
        settings_connection,
        {},
        {11: make_settings(2, "score"), 12: make_settings(1, "score")},
    )
    query = "SELECT id, group_id FROM measure WHERE name = 'score' ORDER BY id"
    assert read_table(settings_connection, query) == [(11, 2), (12, 1)]


def test_update_measure_settings_saves_all_or_nothing(
    settings_connection: sqlite3.Connection,
) -> None:
    query = "SELECT * FROM measure ORDER BY id"

    def read_all() -> tuple[object, ...]:
        # Une liste de couples, pour comparer aussi l'ordre des groupes.
        names = list(list_names(settings_connection).items())
        return read_table(settings_connection, query), names

    before = read_all()
    # « ciel » est un texte : la base refuse de lui donner des décimales.
    with pytest.raises(sqlite3.IntegrityError):
        update_measure_settings(
            settings_connection,
            {1: "activité"},
            {11: make_settings(1, "marche"), 14: make_settings(3, "ciel", 2)},
        )
    assert read_all() == before


WHITE: ColorChoice = {"low_color": None, "middle_color": None, "high_color": None}


def test_update_color_choices_adds_then_removes(
    filled_connection: sqlite3.Connection,
) -> None:
    # La mesure 2 est un texte : elle n'a pas de couleurs.
    assert list_color_choices(filled_connection) == {1: WHITE, 3: WHITE}
    choices: dict[int, ColorChoice] = {
        1: {"low_color": "red", "middle_color": "orange", "high_color": "yellow"},
        3: {"low_color": None, "middle_color": "green", "high_color": "blue"},
    }
    update_color_choices(filled_connection, choices, {})
    assert list_color_choices(filled_connection) == choices
    # La mesure 3, absente de la demande, garde ses couleurs.
    update_color_choices(filled_connection, {1: WHITE}, {})
    assert list_color_choices(filled_connection) == {1: WHITE, 3: choices[3]}


def test_update_color_choices_saves_all_or_nothing(
    filled_connection: sqlite3.Connection,
) -> None:
    red: ColorChoice = {"low_color": "red", "middle_color": None, "high_color": None}
    # La mesure 2 est un texte : la base refuse de lui donner une couleur.
    with pytest.raises(sqlite3.IntegrityError):
        update_color_choices(filled_connection, {1: red, 2: red}, {})
    assert list_color_choices(filled_connection) == {1: WHITE, 3: WHITE}


def test_update_color_choices_keeps_colors_and_thresholds_together(
    filled_connection: sqlite3.Connection,
) -> None:
    red: ColorChoice = {**WHITE, "low_color": "red"}
    fixed: Thresholds = {
        "low_threshold": 6,
        "middle_threshold": None,
        "high_threshold": 123456789.012345,
    }
    update_color_choices(filled_connection, {1: red}, {1: fixed})
    assert list_thresholds(filled_connection)[1] == fixed
    # La base refuse des nombres qui ne vont pas en croissant.
    wrong: Thresholds = {**fixed, "middle_threshold": 5}
    with pytest.raises(sqlite3.IntegrityError):
        update_color_choices(filled_connection, {1: WHITE}, {1: wrong})
    assert list_color_choices(filled_connection)[1] == red
    assert list_thresholds(filled_connection)[1] == fixed


def test_list_thresholds_includes_white_measures(
    filled_connection: sqlite3.Connection,
) -> None:
    _ = filled_connection.execute(
        "UPDATE measure SET low_threshold = -0.1, high_threshold = 12.55 WHERE id = 1"
    )
    # La mesure 2 est un texte.
    assert list_thresholds(filled_connection) == {
        1: {"low_threshold": -0.1, "middle_threshold": None, "high_threshold": 12.55},
        3: {"low_threshold": None, "middle_threshold": None, "high_threshold": None},
    }


@pytest.mark.parametrize(
    "colors",
    [
        {**WHITE, "low_color": "red"},
        {**WHITE, "middle_color": "red"},
        {**WHITE, "high_color": "red"},
    ],
)
def test_colored_values_leave_out_white_measures(
    filled_connection: sqlite3.Connection, colors: ColorChoice
) -> None:
    assert list_colored_values(filled_connection) == {}
    # La mesure 3 n'a aucune valeur.
    update_color_choices(filled_connection, {1: colors, 3: colors}, {})
    values = list_colored_values(filled_connection)
    assert {id: sorted(numbers) for id, numbers in values.items()} == {1: [0, 7.5]}


def test_number_values_include_white_measures(
    filled_connection: sqlite3.Connection,
) -> None:
    # La mesure 2 est un texte, et la mesure 3 n'a aucune valeur.
    values = list_number_values(filled_connection)
    assert {id: sorted(numbers) for id, numbers in values.items()} == {1: [0, 7.5]}


@pytest.fixture
def history_connection(connection: sqlite3.Connection) -> sqlite3.Connection:
    """Deux semaines à cheval sur 2024 et 2025, la mesure 3 n'étant plus suivie."""
    _ = connection.executescript(
        """
        INSERT INTO measure_group (id, name, position) VALUES (1, 'jeux', 1);
        INSERT INTO measure
            (id, group_id, name, position, is_tracked, value_type, decimals)
        VALUES
            (1, 1, 'score', 1, 1, 'number', 1),
            (2, 1, 'lieu', 2, 1, 'text', NULL),
            (3, 1, 'essais', 3, 0, 'number', 0);
        INSERT INTO daily_entry (day)
        VALUES
            ('2024-12-29'), ('2024-12-30'), ('2024-12-31'),
            ('2025-01-05'), ('2025-02-10');
        INSERT INTO daily_comment (day, category, comment, position)
        VALUES ('2025-02-10', 'negative', 'sans valeur', 1);
        INSERT INTO daily_value (measure_id, value_type, day, number_value, text_value)
        VALUES
            (1, 'number', '2024-12-29', 7, NULL),
            (1, 'number', '2024-12-30', 1, NULL),
            (2, 'text', '2024-12-31', NULL, '12'),
            (1, 'number', '2025-01-05', 4, NULL),
            (3, 'number', '2025-01-05', 0, NULL);
        """
    )
    return connection


@pytest.mark.parametrize(
    ("period_type", "expected"),
    [
        ("week", [date(2025, 2, 10), date(2024, 12, 30), date(2024, 12, 23)]),
        ("month", [date(2025, 2, 1), date(2025, 1, 1), date(2024, 12, 1)]),
        ("year", [date(2025, 1, 1), date(2024, 1, 1)]),
    ],
)
def test_list_periods_covers_every_day_latest_first(
    history_connection: sqlite3.Connection,
    period_type: PeriodType,
    expected: list[date],
) -> None:
    assert list_periods(history_connection, period_type) == expected


def test_list_periods_without_any_day(connection: sqlite3.Connection) -> None:
    assert list_periods(connection, "week") == []


def test_year_values_keep_each_day_in_its_year_latest_first(
    history_connection: sqlite3.Connection,
) -> None:
    # La mesure 2 est un texte, et la mesure 3, qui vaut 0, n'est plus suivie.
    # La journée du 10 février n'a qu'un commentaire.
    values = list_year_values(history_connection, 2025)
    assert list(values.items()) == [
        (date(2025, 2, 10), {}),
        (date(2025, 1, 5), {1: 4, 3: 0}),
    ]
    values = list_year_values(history_connection, 2024)
    assert list(values.items()) == [
        (date(2024, 12, 31), {}),
        (date(2024, 12, 30), {1: 1}),
        (date(2024, 12, 29), {1: 7}),
    ]


def test_year_values_include_both_ends_of_the_year(
    connection: sqlite3.Connection,
) -> None:
    days = [date(2025, 12, 31), date(2025, 1, 1)]
    for day in [date(2026, 1, 1), *days, date(2024, 12, 31)]:
        comments: DayComments = {"positive": ["repos"], "negative": []}
        update_daily_entry(connection, day, {"values": {}, "comments": comments})
    assert list(list_year_values(connection, 2025)) == days


def test_year_values_of_a_year_without_any_day(
    history_connection: sqlite3.Connection,
) -> None:
    assert list_year_values(history_connection, 2023) == {}


def make_results(
    mean: float,
    min: float,
    max: float,
    change: float | None = None,
    weighted_mean: float | None = None,
) -> PeriodResults:
    return {
        "mean": mean,
        "min": min,
        "max": max,
        "change": change,
        "weighted_mean": weighted_mean,
    }


def test_week_results_ignore_days_without_value_and_count_zero(
    history_connection: sqlite3.Connection,
) -> None:
    # « lieu » est un texte, et la journée du 10 février n'a qu'un commentaire.
    assert list_period_results(history_connection, "week") == {
        (date(2024, 12, 23), 1): make_results(7, 7, 7),
        (date(2024, 12, 30), 1): make_results(2.5, 1, 4, change=-3),
        (date(2024, 12, 30), 3): make_results(0, 0, 0),
    }


@pytest.mark.parametrize("period_type", ["month", "year"])
def test_month_and_year_results_split_the_week_between_years(
    history_connection: sqlite3.Connection, period_type: PeriodType
) -> None:
    results = list_period_results(history_connection, period_type)
    starts = {"month": date(2024, 12, 1), "year": date(2024, 1, 1)}
    assert results == {
        (starts[period_type], 1): make_results(4, 1, 7),
        (date(2025, 1, 1), 1): make_results(4, 4, 4, change=3),
        (date(2025, 1, 1), 3): make_results(0, 0, 0),
    }


def read_weighted_mean(
    connection: sqlite3.Connection, pairs: Sequence[tuple[float | None, float | None]]
) -> float | None:
    """Enregistre une valeur et un poids par jour, à partir du lundi 9 mars 2026."""
    choice: SummaryChoice = {"summary_types": set(), "weight_id": 3}
    update_summary_choices(connection, {1: choice})
    monday = date(2026, 3, 9)
    for index, (value, weight) in enumerate(pairs):
        day = monday + timedelta(days=index)
        values: dict[int, float | str | None] = {1: value, 3: weight}
        update_daily_entry(connection, day, {"values": values, "comments": NO_COMMENTS})
    return list_period_results(connection, "week")[monday, 1]["weighted_mean"]


@pytest.mark.parametrize(
    ("pairs", "expected"),
    [
        ([(10, 1), (20, 3)], 17.5),
        ([(10, 1), (20, 3), (99, None), (None, 5)], 17.5),
        ([(10, 0), (20, 3)], 20),
        ([(10, 0), (20, 0)], None),
        ([(10, None)], None),
        # En binaire, la somme de ces poids vaut 2,8e-17, et non zéro.
        ([(10, 0.1), (20, 0.2), (30, -0.3)], None),
        ([(100.1, 1), (-100, 1)], 0.05),
    ],
)
def test_weighted_mean_uses_days_with_both_values(
    history_connection: sqlite3.Connection,
    pairs: list[tuple[float | None, float | None]],
    expected: float | None,
) -> None:
    assert read_weighted_mean(history_connection, pairs) == expected


def test_change_starts_from_the_last_known_value(
    history_connection: sqlite3.Connection,
) -> None:
    # Le dernier jour compte, quels que soient les valeurs et l'ordre de saisie.
    for day, value in [(12, 1230.0), (10, 1500.0), (9, 1100.0)]:
        update_daily_entry(
            history_connection,
            date(2026, 3, day),
            {"values": {1: value}, "comments": NO_COMMENTS},
        )
    # La dernière valeur connue est le 4 du 5 janvier 2025.
    start_days: dict[PeriodType, date] = {
        "week": date(2026, 3, 9),
        "month": date(2026, 3, 1),
        "year": date(2026, 1, 1),
    }
    for period_type, start_day in start_days.items():
        results = list_period_results(history_connection, period_type)
        assert results[start_day, 1]["change"] == 1226


def choose_change(connection: sqlite3.Connection, measure_id: int) -> None:
    choice: SummaryChoice = {"summary_types": {"change"}, "weight_id": None}
    update_summary_choices(connection, {measure_id: choice})
    update_color_choices(connection, {measure_id: {**WHITE, "high_color": "red"}}, {})


def test_change_range_covers_every_period_type(
    history_connection: sqlite3.Connection,
) -> None:
    # Monte dans la semaine, le mois et l'année, avec des progressions différentes.
    for day, value in [
        *[(date(2025, 3, 31), 60.3), (date(2025, 4, 1), 10)],
        *[(date(2025, 4, 30), 20.1), (date(2025, 5, 2), 5), (date(2026, 1, 1), 90)],
    ]:
        update_daily_entry(
            history_connection, day, {"values": {1: value}, "comments": NO_COMMENTS}
        )
    choose_change(history_connection, 1)
    period_types: list[PeriodType] = ["week", "month", "year"]
    changes = [
        result["change"]
        for period_type in period_types
        for (_, id), result in list_period_results(
            history_connection, period_type
        ).items()
        if id == 1 and result["change"] is not None
    ]
    assert list_change_ranges(history_connection) == {
        1: {"lowest": min(changes), "highest": max(changes)}
    }


def test_change_range_leaves_out_what_is_not_shown(
    history_connection: sqlite3.Connection,
) -> None:
    # La mesure 3 n'a qu'une valeur, donc aucune progression.
    choose_change(history_connection, 3)
    update_color_choices(history_connection, {1: {**WHITE, "low_color": "red"}}, {})
    assert list_change_ranges(history_connection) == {}
    choose_change(history_connection, 1)
    assert set(list_change_ranges(history_connection)) == {1}
    update_color_choices(history_connection, {1: WHITE}, {})
    assert list_change_ranges(history_connection) == {}


def test_results_between_two_days_are_those_of_the_whole_history(
    history_connection: sqlite3.Connection,
) -> None:
    every_result = list_period_results(history_connection, "week")
    monday = date(2024, 12, 30)
    # La progression a besoin de la semaine d'avant, qui n'est pas demandée.
    assert every_result[monday, 1]["change"] == -3
    assert list_period_results(
        history_connection, "week", monday, date(2025, 1, 5)
    ) == {key: result for key, result in every_result.items() if key[0] == monday}


def test_change_is_not_blurred_by_binary_rounding(
    history_connection: sqlite3.Connection,
) -> None:
    # 68.04 - 75.89 donne -7.849999999999994, qui s'arrondit à -7,8 et non à -7,9.
    for day, value in [(2, 75.89), (9, 68.04)]:
        update_daily_entry(
            history_connection,
            date(2026, 3, day),
            {"values": {1: value}, "comments": NO_COMMENTS},
        )
    results = list_period_results(history_connection, "week")
    assert results[date(2026, 3, 9), 1]["change"] == -7.85


def test_mean_close_to_zero_is_not_blurred_by_binary_rounding(
    history_connection: sqlite3.Connection,
) -> None:
    # En binaire, cette moyenne vaut 0.04999999999999716, qui s'arrondit à 0,0.
    for day, value in [(9, 100.1), (10, -100.0)]:
        update_daily_entry(
            history_connection,
            date(2026, 3, day),
            {"values": {1: value}, "comments": NO_COMMENTS},
        )
    results = list_period_results(history_connection, "week")
    assert results[date(2026, 3, 9), 1]["mean"] == 0.05


def read_everything(connection: sqlite3.Connection) -> list[list[tuple[object, ...]]]:
    tables = ("measure_group", "measure", "measure_summary")
    tables += ("daily_entry", "daily_comment", "daily_value")
    return [
        read_table(connection, f"SELECT * FROM {table} ORDER BY 1") for table in tables
    ]


def test_delete_measure_erases_it_with_its_values(
    settings_connection: sqlite3.Connection,
) -> None:
    _ = settings_connection.executescript(
        """
        INSERT INTO daily_entry (day)
        VALUES ('2026-03-15'), ('2026-03-16'), ('2026-03-17');
        INSERT INTO daily_comment (day, category, comment, position)
        VALUES ('2026-03-16', 'negative', 'repos', 1);
        INSERT INTO daily_value (measure_id, value_type, day, number_value)
        VALUES
            (11, 'number', '2026-03-14', 1), (11, 'number', '2026-03-15', 2),
            (11, 'number', '2026-03-16', 3), (12, 'number', '2026-03-17', 4);
        """
    )
    delete_measure(settings_connection, 11, 3)
    query = "SELECT id FROM measure ORDER BY id"
    assert read_table(settings_connection, query) == [(10,), (12,), (13,), (14,)]
    query = "SELECT * FROM measure_summary"
    assert read_table(settings_connection, query) == [(10, "number", "mean")]
    # Le 15 n'avait que cette mesure. Le 16 aussi, mais il a un commentaire.
    query = "SELECT * FROM daily_entry ORDER BY day"
    assert read_table(settings_connection, query) == [
        *[("2026-03-14",), ("2026-03-16",), ("2026-03-17",)]
    ]
    query = "SELECT measure_id, day FROM daily_value ORDER BY measure_id"
    assert read_table(settings_connection, query) == [
        *[(10, "2026-03-14"), (12, "2026-03-17"), (14, "2026-03-14")]
    ]


def test_delete_measure_leaves_the_others_as_they_are(
    settings_connection: sqlite3.Connection,
) -> None:
    before = read_everything(settings_connection)
    new = make_measure(1, "vélo")
    create_measure(settings_connection, new)
    # Une mesure sans valeur se supprime aussi.
    delete_measure(settings_connection, 15, 0)
    assert read_everything(settings_connection) == before
    # Une mesure pondérée libère son poids, qui peut alors être supprimé.
    delete_measure(settings_connection, 11, 0)
    delete_measure(settings_connection, 10, 1)
    assert list_names(settings_connection)["sport"] == []


@pytest.mark.parametrize(
    ("measure_id", "value_count", "error"),
    [
        # « pas » a une valeur et sert de poids.
        (10, 1, WeightInUseError),
        (10, 0, ValuesChangedError),
        (14, 2, ValuesChangedError),
        # Déjà supprimée depuis l'affichage de la confirmation.
        (99, 1, ValuesChangedError),
    ],
)
def test_refused_deletion_erases_nothing(
    settings_connection: sqlite3.Connection,
    measure_id: int,
    value_count: int,
    error: type[Exception],
) -> None:
    before = read_everything(settings_connection)
    with pytest.raises(error):
        delete_measure(settings_connection, measure_id, value_count)
    assert not settings_connection.in_transaction
    assert read_everything(settings_connection) == before


def test_delete_group_only_removes_an_empty_one(
    settings_connection: sqlite3.Connection,
) -> None:
    create_group(settings_connection, "maison")
    before = read_everything(settings_connection)
    with pytest.raises(GroupNotEmptyError):
        delete_group(settings_connection, 3)
    assert not settings_connection.in_transaction
    assert read_everything(settings_connection) == before
    delete_group(settings_connection, 4)
    assert list(list_names(settings_connection)) == ["jeux", "sport", "météo"]
    # Le groupe se libère quand sa dernière mesure est supprimée.
    delete_measure(settings_connection, 14, 1)
    delete_group(settings_connection, 3)
    assert list(list_names(settings_connection)) == ["jeux", "sport"]


def test_every_weather_column_can_be_received(connection: sqlite3.Connection) -> None:
    create_group(connection, "météo")
    for name in WEATHER_TITLES:
        create_measure(connection, make_measure(1, name))
    assert list_weather_measures(connection) == {}
    choices: dict[WeatherColumn, int] = {
        name: id for id, name in enumerate(WEATHER_TITLES, start=1)
    }
    replace_weather_measures(connection, choices)
    assert list_weather_measures(connection) == choices


def test_weather_choices_are_replaced_as_a_whole(
    settings_connection: sqlite3.Connection,
) -> None:
    replace_weather_measures(
        settings_connection,
        {"weather_code": 10, "sunshine_duration": 11, "precipitation_sum": 12},
    )
    # Deux mesures échangent leurs colonnes, et la troisième perd la sienne.
    swapped: dict[WeatherColumn, int] = {"weather_code": 11, "sunshine_duration": 10}
    replace_weather_measures(settings_connection, swapped)
    assert list_weather_measures(settings_connection) == swapped
    replace_weather_measures(settings_connection, {})
    assert list_weather_measures(settings_connection) == {}


def test_text_measure_cannot_receive_the_weather(
    settings_connection: sqlite3.Connection,
) -> None:
    choices: dict[WeatherColumn, int] = {"weather_code": 10, "sunshine_duration": 14}
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"), settings_connection:
        replace_weather_measures(settings_connection, choices)
    assert list_weather_measures(settings_connection) == {}


def test_weather_choice_follows_a_renamed_or_moved_measure(
    settings_connection: sqlite3.Connection,
) -> None:
    replace_weather_measures(settings_connection, {"weather_code": 12})
    settings_connection.commit()
    update_measure_settings(settings_connection, {}, {12: make_settings(3, "temps")})
    assert list_names(settings_connection)["météo"] == ["ciel", "temps"]
    assert list_weather_measures(settings_connection) == {"weather_code": 12}


def test_deleted_measure_frees_its_weather_column(
    settings_connection: sqlite3.Connection,
) -> None:
    replace_weather_measures(
        settings_connection, {"weather_code": 12, "sunshine_duration": 13}
    )
    settings_connection.commit()
    delete_measure(settings_connection, 12, 0)
    assert list_weather_measures(settings_connection) == {"sunshine_duration": 13}
