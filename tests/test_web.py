import re
import sqlite3
from collections.abc import Iterable, Iterator, Mapping
from contextlib import closing
from datetime import date
from html import unescape
from io import BytesIO
from pathlib import Path
from typing import cast

import pytest
from flask.testing import FlaskClient
from werkzeug.test import TestResponse

from tests.ods import Value, make_ods
from tests.weather import make_weather_file
from vidimost.database import connect
from vidimost.display import COLOR_THRESHOLDS
from vidimost.repository import (
    ColorChoice,
    DailyEntry,
    SummaryChoice,
    create_group,
    list_color_choices,
    list_days,
    list_groups,
    list_summary_choices,
    list_thresholds,
    read_daily_entry,
)
from vidimost.web import create_app

# Adresse complète ou relative au protocole, qui ferait sortir le navigateur.
EXTERNAL_URL = re.compile(r"(?:https?:)?//\w")
# Adresse et libellé de chaque entrée du menu, dans l'ordre.
MENU = [
    ("/days", "Journée"),
    ("/summaries/week", "Résumés"),
    ("/evolution", "Évolution"),
    ("/measures", "Mesures"),
    ("/import", "Importer"),
]
# Date du jour pendant les tests.
TODAY = date(2026, 3, 15)


@pytest.fixture
def client(database_path: Path) -> FlaskClient:
    return create_app(database_path, lambda: TODAY).test_client()


@pytest.fixture
def filled_client(client: FlaskClient, database_path: Path) -> FlaskClient:
    with closing(connect(database_path)) as connection:
        _ = connection.executescript(
            """
            INSERT INTO measure_group (id, name, position)
            VALUES (1, 'météo', 2), (2, 'sport', 1), (3, 'jeux', 3);
            INSERT INTO measure (group_id, name, position, value_type, unit, decimals)
            VALUES
                (1, 'température', 1, 'number', '°C', 0),
                (1, 'ciel', 2, 'text', NULL, NULL),
                (2, '<b>pas</b>', 1, 'number', NULL, 1);
            """
        )
    return client


def read_cells(html: str) -> list[str]:
    # Les formulaires, avant la première section, ont aussi des titres. Une case qui
    # contient un lien n'est pas rendue.
    groups = html.partition("<section>")[2]
    cells: list[str] = re.findall(r"<(?:h2|td)>([^<]*)</(?:h2|td)>", groups)
    return cells


def submit(client: FlaskClient, url: str, **fields: str) -> TestResponse:
    headers = {"Origin": "http://localhost"}
    return client.post(url, data=fields, headers=headers)


def submit_day(client: FlaskClient, day: str, **fields: str) -> TestResponse:
    """Envoie aussi les champs de commentaires, vides sauf s'ils sont donnés."""
    comments = {"positive-comments": "", "negative-comments": ""}
    return submit(client, f"/days/{day}", **comments | fields)


def test_measures_says_there_is_no_group(client: FlaskClient) -> None:
    response = client.get("/measures")
    assert response.status_code == 200
    assert "Aucun groupe pour l'instant. Créez-en un" in response.text


def test_measures_shows_groups_and_settings_in_order(
    filled_client: FlaskClient,
) -> None:
    html = filled_client.get("/measures").text
    assert read_cells(html) == [
        *("sport", "&lt;b&gt;pas&lt;/b&gt;", "nombre", "", "1"),
        *("météo", "température", "nombre", "°C", "0"),
        *("ciel", "texte", "", ""),
        "jeux",
    ]
    assert html.count("Aucune mesure dans ce groupe.") == 1


@pytest.mark.parametrize(
    "page",
    [
        *("/measures", "/measure-settings", "/summary-choices", "/color-choices"),
        "/import",
        *("/summaries/week", "/summaries/day", "/evolution"),
        *("/days/2026-03-14", "/days/2026-02-30"),
    ],
)
def test_pages_reference_no_other_server(client: FlaskClient, page: str) -> None:
    html = client.get(page).text
    assert EXTERNAL_URL.search(html) is None
    assert '<link rel="stylesheet" href="/static/style.css">' in html


def read_menu(html: str) -> tuple[list[tuple[str, str]], list[str]]:
    """Rend les entrées du menu, puis les libellés de celles qui sont actives."""
    menu = html.partition('<nav class="menu" aria-label="Menu">')[2]
    links: list[tuple[str, str, str]] = re.findall(
        r'<a href="(.*?)"( aria-current="true")?>(.*?)</a>',
        menu.partition("</nav>")[0],
    )
    return (
        [(url, label) for url, _, label in links],
        [label for _, current, label in links if current],
    )


@pytest.mark.parametrize(
    ("page", "active"),
    [
        ("/days/2026-03-15", "Journée"),
        ("/days/2026-03-14", "Journée"),
        # Date impossible : la page d'erreur a aussi le menu.
        ("/days/2026-02-30", "Journée"),
        ("/summaries/day", "Résumés"),
        ("/summaries/week", "Résumés"),
        ("/summaries/month", "Résumés"),
        ("/summaries/year", "Résumés"),
        ("/evolution", "Évolution"),
        ("/measures", "Mesures"),
        ("/summary-choices", "Mesures"),
        ("/color-choices", "Mesures"),
        # Mesure et groupe inconnus : la page qui le dit a aussi le menu.
        ("/measures/1/deletion", "Mesures"),
        ("/measure-groups/1/deletion", "Mesures"),
        ("/import", "Importer"),
    ],
)
def test_pages_have_the_menu_and_highlight_their_entry(
    client: FlaskClient, page: str, active: str
) -> None:
    html = client.get(page).text
    assert read_menu(html) == (MENU, [active])
    assert "Accueil" not in html


def test_refused_forms_keep_the_menu(filled_client: FlaskClient) -> None:
    comments = {"positive-comments": "", "negative-comments": ""}
    refusals: list[tuple[str, str, dict[str, str]]] = [
        ("/days/2026-03-14", "Journée", {"measure-1": "12;5", **comments}),
        ("/measure-groups", "Mesures", {"name": ""}),
        ("/summary-choices", "Mesures", {"weight-1": "2"}),
        ("/import", "Importer", {}),
        ("/import/weather", "Importer", {}),
    ]
    for url, active, fields in refusals:
        response = submit(filled_client, url, **fields)
        assert response.status_code == 422
        assert read_menu(response.text) == (MENU, [active])


def test_empty_pages_show_an_information(client: FlaskClient) -> None:
    pages = [
        *("/days/2026-03-15", "/measures"),
        *("/measure-settings", "/summary-choices", "/color-choices"),
        "/import",
    ]
    for page in pages:
        assert client.get(page).text.count('<p class="info">Aucun') == 1
    # Ni résumé choisi, ni journée enregistrée.
    assert client.get("/summaries/week").text.count('<p class="info">Aucun') == 2


def test_empty_group_shows_an_information(filled_client: FlaskClient) -> None:
    assert '<p class="info">Aucune' in filled_client.get("/measures").text


def test_submit_group_adds_it_last_and_redirects(filled_client: FlaskClient) -> None:
    response = submit(filled_client, "/measure-groups", name="  sommeil ")
    assert (response.status_code, response.location) == (303, "/measures")
    assert read_cells(filled_client.get("/measures").text)[-1] == "sommeil"


@pytest.mark.parametrize(
    ("name", "message"),
    [
        ("", "Le nom du groupe est vide."),
        ("   ", "Le nom du groupe est vide."),
        ("x" * 51, "Le nom du groupe dépasse 50 caractères."),
        ("sport", "Le nom du groupe est déjà pris : « sport »."),
    ],
)
def test_submit_group_explains_refusal_and_keeps_input(
    filled_client: FlaskClient, name: str, message: str
) -> None:
    before = read_cells(filled_client.get("/measures").text)
    response = submit(filled_client, "/measure-groups", name=name)
    assert response.status_code == 422
    assert message in response.text
    assert f'name="name" value="{name}"' in response.text
    assert read_cells(filled_client.get("/measures").text) == before


def test_measure_form_needs_a_group(client: FlaskClient, database_path: Path) -> None:
    assert "Ajouter une mesure" not in client.get("/measures").text
    with closing(connect(database_path)) as connection:
        create_group(connection, "sport")
    assert "Ajouter une mesure" in client.get("/measures").text


def test_submit_measure_adds_it_last_and_redirects(filled_client: FlaskClient) -> None:
    fields = {"group_id": "3", "value_type": "number", "unit": "pts", "decimals": "2"}
    for name in ("température", "score"):
        response = submit(filled_client, "/measures", name=name, **fields)
        assert (response.status_code, response.location) == (303, "/measures")
    assert read_cells(filled_client.get("/measures").text)[-9:] == [
        "jeux",
        *("température", "nombre", "pts", "2"),
        *("score", "nombre", "pts", "2"),
    ]


def test_submit_measure_explains_refusal_and_keeps_input(
    filled_client: FlaskClient,
) -> None:
    before = read_cells(filled_client.get("/measures").text)
    response = submit(
        filled_client,
        "/measures",
        group_id="3",
        name="",
        value_type="number",
        unit="kilomètres/h",
        decimals="11",
    )
    assert response.status_code == 422
    assert "Le nom de la mesure est vide." in response.text
    assert "L&#39;unité dépasse 10 caractères." in response.text
    assert "un entier de 0 à 10." in response.text
    assert '<option value="3" selected>jeux</option>' in response.text
    assert 'value="number" checked' in response.text
    assert 'name="unit" value="kilomètres/h"' in response.text
    assert 'name="decimals" value="11"' in response.text
    assert read_cells(filled_client.get("/measures").text) == before


def test_submit_measure_refuses_name_taken_in_its_group(
    filled_client: FlaskClient,
) -> None:
    response = submit(
        filled_client, "/measures", group_id="1", name=" ciel ", value_type="text"
    )
    assert response.status_code == 422
    assert "déjà pris dans ce groupe : « ciel »." in response.text
    assert 'value="text" checked' in response.text


# Aucune page n'accepte d'envoi à l'adresse « / » : une demande qui passe le
# contrôle d'origine y reçoit donc 405, et une demande refusée 403.
@pytest.mark.parametrize(
    ("host", "origin", "status"),
    [
        ("127.0.0.1:8000", "http://127.0.0.1:8000", 405),
        ("localhost:8000", "http://localhost:8000", 405),
        ("127.0.0.1:8000", "https://example.com", 403),
        ("127.0.0.1:8000", "http://127.0.0.1:9000", 403),
        ("127.0.0.1:8000", "http://127.0.0.1:8000.example.com", 403),
        ("127.0.0.1:8000", "null", 403),
        ("127.0.0.1:8000", None, 403),
        ("example.com", "http://example.com", 400),
    ],
)
def test_changes_are_accepted_only_from_vidimost(
    client: FlaskClient, host: str, origin: str | None, status: int
) -> None:
    headers = {"Host": host} | ({"Origin": origin} if origin else {})
    assert client.post("/", headers=headers).status_code == status


@pytest.mark.parametrize("method", ["PUT", "PATCH", "DELETE"])
def test_every_kind_of_change_is_checked(client: FlaskClient, method: str) -> None:
    headers = {"Origin": "https://example.com"}
    assert client.open("/", method=method, headers=headers).status_code == 403


def test_reading_from_a_link_on_another_site_is_allowed(client: FlaskClient) -> None:
    headers = {"Origin": "https://example.com"}
    assert client.get("/measures", headers=headers).status_code == 200


@pytest.mark.parametrize(
    ("host", "status"),
    [
        ("127.0.0.1:8000", 200),
        ("localhost:8000", 200),
        ("example.com", 400),
        ("192.168.1.10:8000", 400),
        ("localhost.example.com", 400),
    ],
)
def test_pages_are_served_only_to_trusted_hosts(
    client: FlaskClient, host: str, status: int
) -> None:
    assert client.get("/measures", headers={"Host": host}).status_code == status


@pytest.fixture
def day_client(filled_client: FlaskClient, database_path: Path) -> FlaskClient:
    with closing(connect(database_path)) as connection:
        _ = connection.executescript(
            """
            INSERT INTO measure
                (id, group_id, name, position, is_tracked, value_type, decimals)
            VALUES (9, 1, 'pluie', 3, 0, 'number', 1);
            INSERT INTO daily_entry (day) VALUES ('2026-03-14');
            INSERT INTO daily_comment (day, category, comment, position)
            VALUES
                ('2026-03-14', 'positive', 'jour <de> marche', 1),
                ('2026-03-14', 'positive', 'soleil', 2),
                ('2026-03-14', 'negative', 'genou', 1);
            INSERT INTO daily_value
                (measure_id, value_type, day, number_value, text_value)
            VALUES
                (1, 'number', '2026-03-14', 12.55, NULL),
                (2, 'text', '2026-03-14', NULL, 'gris "clair"'),
                (3, 'number', '2026-03-14', 0, NULL);
            """
        )
    return filled_client


def read_fields(html: str) -> list[tuple[str, str]]:
    """Rend le libellé et le contenu de chaque champ de mesure."""
    fields: list[tuple[str, str]] = re.findall(
        r'<label for="measure-\d+">(.*?)</label>\s*<input [^>]*value="(.*?)"', html
    )
    return fields


def read_comments(html: str) -> list[tuple[str, str]]:
    """Rend le libellé et le contenu de chaque champ de commentaires."""
    fields: list[tuple[str, str]] = re.findall(
        r'<label for="\w+-comments">(.*?)</label>\s*<textarea [^>]*>\n(.*?)</textarea>',
        html,
        re.DOTALL,
    )
    return [(label, unescape(text)) for label, text in fields]


def test_root_and_menu_lead_to_today(client: FlaskClient) -> None:
    for page in ["/", "/days"]:
        response = client.get(page)
        assert (response.status_code, response.location) == (303, "/days/2026-03-15")


def test_root_shows_today_with_or_without_measures(
    client: FlaskClient, database_path: Path
) -> None:
    page = client.get("/", follow_redirects=True).text
    assert "<h1>dimanche 15 mars 2026</h1>" in page
    assert "Aucune mesure n'est suivie." in page
    with closing(connect(database_path)) as connection:
        _ = connection.executescript(
            """
            INSERT INTO measure_group (id, name, position) VALUES (1, 'sport', 1);
            INSERT INTO measure (group_id, name, position, value_type, decimals)
            VALUES (1, 'vélo', 1, 'number', 1);
            """
        )
    page = client.get("/", follow_redirects=True).text
    assert "<h1>dimanche 15 mars 2026</h1>" in page
    assert read_fields(page) == [("vélo", "")]


def test_date_field_leads_to_its_day(client: FlaskClient) -> None:
    assert client.get("/days?day=2025-01-31").location == "/days/2025-01-31"


def test_day_shows_tracked_measures_in_order_with_values(
    day_client: FlaskClient,
) -> None:
    response = day_client.get("/days/2026-03-14")
    assert response.status_code == 200
    assert "<h1>samedi 14 mars 2026</h1>" in response.text
    assert read_fields(response.text) == [
        ("&lt;b&gt;pas&lt;/b&gt;", "0"),
        ("température (°C)", "12,55"),
        ("ciel", "gris &#34;clair&#34;"),
    ]
    assert re.findall(r"<legend>(.*?)</legend>", response.text) == [
        *("sport", "météo", "Commentaires")
    ]
    assert read_comments(response.text) == [
        ("Positif", "jour <de> marche\nsoleil"),
        ("Négatif", "genou"),
    ]


def test_day_without_entry_has_empty_fields(day_client: FlaskClient) -> None:
    html = day_client.get("/days/2020-01-01").text
    fields = [*read_fields(html), *read_comments(html)]
    assert [value for _, value in fields] == [""] * 5


@pytest.mark.parametrize(
    ("day", "links"),
    [
        ("2026-03-01", ["/days/2026-02-28", "/days/2026-03-02"]),
        ("2026-03-15", ["/days/2026-03-14"]),
        ("0001-01-01", ["/days/0001-01-02"]),
    ],
)
def test_day_links_to_its_neighbours(
    client: FlaskClient, day: str, links: list[str]
) -> None:
    html = client.get(f"/days/{day}").text
    assert re.findall(r'<a href="(/days/.*?)">Jour', html) == links


@pytest.mark.parametrize(
    ("day", "message"),
    [
        ("2026-03-16", "pas encore commencé"),
        ("2026-02-30", "La date « 2026-02-30 » n&#39;existe pas."),
        ("<b>", "La date « &lt;b&gt; » n&#39;existe pas."),
    ],
)
def test_day_refuses_future_and_impossible_dates(
    day_client: FlaskClient, day: str, message: str
) -> None:
    response = day_client.get(f"/days/{day}")
    assert response.status_code == 404
    assert message in response.text
    assert read_fields(response.text) == []


def test_day_invites_to_create_a_measure(client: FlaskClient) -> None:
    html = client.get("/days/2026-03-15").text
    assert "Aucune mesure n'est suivie." in html
    assert '<a href="/measures">Créez-en une</a>' in html
    assert "<textarea" not in html


SAVED = "Journée enregistrée."


def read_entry(database_path: Path, day: date) -> DailyEntry:
    with closing(connect(database_path)) as connection:
        return read_daily_entry(connection, day)


def test_submit_day_saves_then_completes_it(
    filled_client: FlaskClient, database_path: Path
) -> None:
    url = "/days/2026-03-14"
    assert SAVED not in filled_client.get(url).text
    comments = {
        "positive-comments": " un \r\n\r\ndeux, trois\r\nun",
        "negative-comments": "un",
    }
    first = {"measure-1": "12.5", "measure-2": "", "measure-3": "0", **comments}
    response = submit(filled_client, url, **first)
    assert (response.status_code, response.location) == (303, f"{url}?saved=1")
    page = filled_client.get(f"{url}?saved=1").text
    assert SAVED in page
    assert read_comments(page) == [("Positif", "un\ndeux, trois"), ("Négatif", "un")]
    assert [value for _, value in read_fields(page)] == ["0", "12,5", ""]
    _ = submit(filled_client, url, **first | {"measure-2": "gris"})
    assert read_entry(database_path, date(2026, 3, 14)) == {
        "values": {1: 12.5, 2: "gris", 3: 0.0},
        "comments": {"positive": ["un", "deux, trois"], "negative": ["un"]},
    }


def test_submit_day_explains_refusal_and_keeps_input(
    day_client: FlaskClient, database_path: Path
) -> None:
    day = date(2026, 3, 14)
    before = read_entry(database_path, day)
    fields = {"measure-1": "12;5", "measure-2": " <gris>", "measure-3": "1" * 16}
    comments = {"positive-comments": "\r\nnouveau", "negative-comments": "a\r\n\r\na"}
    response = submit_day(day_client, "2026-03-14", **fields, **comments)
    assert response.status_code == 422
    assert "Rien n'a été enregistré" in response.text
    assert "« température » attend un nombre" in response.text
    assert "« &lt;b&gt;pas&lt;/b&gt; » dépasse 15 chiffres." in response.text
    assert [value for _, value in read_fields(response.text)] == [
        *("1" * 16, "12;5", " &lt;gris&gt;"),
    ]
    assert [text.splitlines() for _, text in read_comments(response.text)] == [
        *(["", "nouveau"], ["a", "", "a"])
    ]
    assert read_entry(database_path, day) == before


def test_refused_day_shows_saved_value_of_a_field_not_received(
    day_client: FlaskClient,
) -> None:
    response = submit_day(day_client, "2026-03-14", **{"measure-1": "abc"})
    values = [value for _, value in read_fields(response.text)]
    assert values == ["0", "abc", "gris &#34;clair&#34;"]


def test_submit_day_leaves_untracked_measures_alone(
    day_client: FlaskClient, database_path: Path
) -> None:
    day = date(2026, 3, 14)
    with closing(connect(database_path)) as connection, connection:
        _ = connection.execute(
            """
            INSERT INTO daily_value (measure_id, value_type, day, number_value)
            VALUES (9, 'number', '2026-03-14', 4)
            """
        )
    fields = {"measure-1": "", "measure-2": "", "measure-3": ""}
    _ = submit_day(day_client, "2026-03-14", **fields)
    assert read_entry(database_path, day) == {
        "values": {9: 4.0},
        "comments": {"positive": [], "negative": []},
    }


def test_submit_day_changes_only_the_edited_comments(
    day_client: FlaskClient, database_path: Path
) -> None:
    day = date(2026, 3, 14)
    values = read_entry(database_path, day)["values"]
    # « soleil » est effacé, et « genou » change de liste.
    comments = {"positive-comments": "jour <de> marche\r\ngenou"}
    fields = {"measure-1": "12,55", "measure-2": 'gris "clair"', "measure-3": "0"}
    assert submit_day(day_client, f"{day}", **fields, **comments).status_code == 303
    assert read_entry(database_path, day) == {
        "values": values,
        "comments": {"positive": ["jour <de> marche", "genou"], "negative": []},
    }


@pytest.mark.parametrize("name", ["comment", "positive-comments", "negative-comments"])
def test_submit_day_refuses_a_page_without_both_comment_fields(
    day_client: FlaskClient, database_path: Path, name: str
) -> None:
    day = date(2026, 3, 14)
    before = read_entry(database_path, day)
    # Sans ce refus, une page ouverte avant la mise à jour effacerait les deux listes.
    response = submit(day_client, f"/days/{day}", **{"measure-1": "1", name: "vu"})
    assert response.status_code == 400
    assert read_entry(database_path, day) == before


def test_submit_day_saves_a_measure_untracked_since_the_page_was_opened(
    day_client: FlaskClient, database_path: Path
) -> None:
    day = "2026-03-14"
    # La mesure 9 n'est plus suivie, mais son champ était encore dans la page.
    fields = {"measure-1": "abc", "measure-9": "5"}
    response = submit_day(day_client, day, **fields)
    assert response.status_code == 422
    # Sans ce champ, la valeur serait perdue à l'envoi suivant.
    assert read_fields(response.text)[-1] == ("pluie", "5")
    response = submit_day(day_client, day, **fields | {"measure-9": "5;"})
    assert "« pluie » attend un nombre" in response.text
    assert submit_day(day_client, day, **fields | {"measure-1": "7"}).status_code == 303
    values = read_entry(database_path, date(2026, 3, 14))["values"]
    assert (values[1], values[9]) == (7.0, 5.0)
    assert "pluie" not in day_client.get(f"/days/{day}").text


def test_day_keeps_each_error_with_its_field(day_client: FlaskClient) -> None:
    html = submit_day(day_client, "2026-03-14", **{"measure-1": "12;5"}).text
    # Séparés, un champ et son message occuperaient deux cases de la grille.
    refused = next(
        field for field in html.split('<div class="field">') if "aria-invalid" in field
    )
    assert 'id="measure-1"' in refused
    assert 'id="measure-1-error" role="alert"' in refused.partition("</div>")[0]


def test_only_a_refused_day_places_the_cursor_itself(day_client: FlaskClient) -> None:
    # Sinon, `day.js` le place dans la première mesure.
    page = day_client.get("/days/2026-03-14").text
    assert "autofocus" not in page
    assert "data-unsaved" not in page
    page = submit_day(day_client, "2026-03-14", **{"measure-1": "12;5"}).text
    assert re.findall(r'<input id="(.*?)"[^>]* autofocus>', page) == ["measure-1"]
    assert "data-unsaved" in page


@pytest.mark.parametrize("day", ["2026-03-16", "2026-02-30"])
def test_submit_day_refuses_future_and_impossible_dates(
    day_client: FlaskClient, database_path: Path, day: str
) -> None:
    response = submit_day(day_client, day, **{"measure-1": "1"})
    assert response.status_code == 404
    assert read_entry(database_path, date(2026, 3, 16))["values"] == {}


def test_form_sends_to_the_displayed_day(day_client: FlaskClient) -> None:
    # Même si minuit passe pendant la saisie, ou après un enregistrement.
    page = day_client.get("/days/2026-03-14?saved=1").text
    assert 'method="post" action="/days/2026-03-14"' in page


def test_submit_day_refuses_other_sites(
    day_client: FlaskClient, database_path: Path
) -> None:
    before = read_entry(database_path, date(2026, 3, 14))
    response = day_client.post(
        "/days/2026-03-14",
        data={"measure-1": "1"},
        headers={"Origin": "https://example.com"},
    )
    assert response.status_code == 403
    assert read_entry(database_path, date(2026, 3, 14)) == before


def test_only_a_refused_day_is_marked_unsaved(day_client: FlaskClient) -> None:
    url = "/days/2026-03-14"
    assert " data-unsaved>" not in day_client.get(url).text
    page = submit_day(day_client, "2026-03-14", **{"measure-1": "abc"}).text
    assert " data-unsaved>" in page


def test_day_script_is_served(day_client: FlaskClient) -> None:
    assert '<script src="/static/day.js">' in day_client.get("/days/2026-03-14").text
    assert day_client.get("/static/day.js").status_code == 200


def make_history_file(*days: list[Value], **other_sheets: list[list[Value]]) -> BytesIO:
    header: list[list[Value]] = [[None, "sport", "commentaire"], ["jour", "vélo"]]
    return make_ods({"jours": [*header, *days], **other_sheets})


def submit_file(
    client: FlaskClient, file: BytesIO, origin: str = "http://localhost"
) -> TestResponse:
    data = {"file": (file, "historique.ods")}
    return client.post("/import", data=data, headers={"Origin": origin})


def read_table_cells(html: str) -> list[str]:
    cells: list[str] = re.findall(r"<td>(.*?)</td>", html)
    return cells


def test_import_says_what_the_file_must_have(client: FlaskClient) -> None:
    html = client.get("/import").text
    assert "Le fichier doit avoir un onglet « jours », le seul qui est lu." in html
    assert 'enctype="multipart/form-data"' in html
    assert "Import terminé" not in html


@pytest.mark.parametrize("page", ["/import", "/measure-settings"])
def test_pages_warn_that_the_import_goes_by_names(
    filled_client: FlaskClient, page: str
) -> None:
    html = filled_client.get(page).text
    warning = html.partition('<p class="warning">')[2].partition("</p>")[0]
    assert "reconnaît une mesure à son groupe et à son nom" in warning
    assert "changez-le aussi dans le tableur" in warning
    assert "créera la mesure en double" in warning


def test_import_saves_the_history_and_counts_it(
    client: FlaskClient, database_path: Path
) -> None:
    day = date(2026, 3, 14)
    response = submit_file(client, make_history_file([day, 12.5, "Lyon, genou"]))
    assert response.status_code == 200
    assert read_table_cells(response.text) == [
        *("Groupes", "1", "Mesures", "1", "Journées", "1"),
        *("Valeurs", "1", "Commentaires", "2"),
    ]
    assert "Rien n'a été écarté." in response.text
    assert read_entry(database_path, day) == {
        "values": {1: 12.5},
        "comments": {"positive": ["Lyon", "genou"], "negative": []},
    }
    # Le tableur contient des données personnelles : il n'en reste aucune copie.
    assert list(database_path.parent.iterdir()) == [database_path]


def test_import_ignores_the_other_sheets(
    client: FlaskClient, database_path: Path
) -> None:
    day: list[Value] = [date(2026, 3, 14), 12.5, "Lyon"]
    # Onglets que Vidimost lisait auparavant : l'un est lisible, l'autre non.
    weeks: list[list[Value]] = [[None, "commentaire"], [], ["2026//10", "vacances"]]
    months: list[list[Value]] = [["#DIV/0!", 3]]
    file = make_history_file(day, semaines=weeks, mois=months)
    first = submit_file(client, file)
    assert first.status_code == 200
    assert read_table_cells(first.text)[1::2] == ["1"] * 5
    assert "Rien n'a été écarté." in first.text
    before = read_entry(database_path, date(2026, 3, 14))
    second = submit_file(client, make_history_file(day))
    assert read_table_cells(second.text)[1::2] == ["0"] * 5
    assert read_entry(database_path, date(2026, 3, 14)) == before


def test_second_import_adds_nothing(client: FlaskClient) -> None:
    day: list[Value] = [date(2026, 3, 14), 12.5, "jour de marche"]
    _ = submit_file(client, make_history_file(day))
    response = submit_file(client, make_history_file(day))
    assert read_table_cells(response.text)[1::2] == ["0"] * 5
    assert "Rien n'a été écarté." in response.text


def test_import_lists_what_is_left_out(client: FlaskClient) -> None:
    file = make_history_file(
        [date(2026, 3, 13), 1],
        [date(2026, 3, 14), "<b>12;5</b>"],
        # Au lendemain de la date du jour.
        [date(2026, 3, 16), 3],
    )
    html = submit_file(client, file).text
    assert '<h2 class="success">Import terminé</h2>' in html
    assert "Non repris : 2" in html
    assert '<p class="warning">Cette liste n\'est pas conservée' in html
    assert read_table_cells(html)[10:] == [
        "2026-03-14",
        "sport / vélo",
        "&lt;b&gt;12;5&lt;/b&gt;",
        "« vélo » attend un nombre, comme 12,5 ou -3, "
        + "et non « &lt;b&gt;12;5&lt;/b&gt; ».",
        "2026-03-16",
        "sport / vélo",
        "3",
        "Cette journée n&#39;a pas encore commencé.",
    ]


def test_import_explains_refusal_and_saves_nothing(
    client: FlaskClient, database_path: Path
) -> None:
    for file, message in [
        (BytesIO(b"date;pas"), "Le fichier n&#39;est pas un tableur .ods lisible."),
        (make_ods({"semaines": []}), "L&#39;onglet « jours » manque"),
    ]:
        response = submit_file(client, file)
        assert response.status_code == 422
        assert f"Rien n&#39;a été importé. {message}" in response.text
        assert "Import terminé" not in response.text
    with closing(connect(database_path)) as connection:
        assert list_groups(connection) == []


def test_import_needs_a_file(client: FlaskClient) -> None:
    headers = {"Origin": "http://localhost"}
    # Ce qu'envoie un navigateur quand aucun fichier n'est choisi.
    data = {"file": (BytesIO(), "")}
    for response in (
        client.post("/import", headers=headers),
        client.post("/import", data=data, headers=headers),
    ):
        assert response.status_code == 422
        assert "Aucun fichier n&#39;est choisi." in response.text


def test_import_explains_a_database_error(
    client: FlaskClient, database_path: Path
) -> None:
    database_path.unlink()
    response = submit_file(client, make_history_file())
    assert response.status_code == 500
    assert "La base a refusé l&#39;enregistrement" in response.text


def test_import_refuses_other_sites(client: FlaskClient, database_path: Path) -> None:
    file = make_history_file([date(2026, 3, 14), 12.5])
    assert submit_file(client, file, "https://example.com").status_code == 403
    with closing(connect(database_path)) as connection:
        assert list_days(connection) == set()


# Colonnes et titres d'un fichier, puis les choix : les mesures 1 et 3 sont des nombres.
WEATHER_FILE_TITLES = ["sunshine_duration (s)", "weather_code (wmo code)"]
WEATHER_CHOICES = {"sunshine_duration": "1", "weather_code": "3"}


def submit_weather_file(
    client: FlaskClient,
    file: BytesIO,
    choices: Mapping[str, str] = WEATHER_CHOICES,
    origin: str = "http://localhost",
) -> TestResponse:
    data = {**choices, "file": (file, "météo (2).csv")}
    return client.post("/import/weather", data=data, headers={"Origin": origin})


def read_weather_choices(html: str) -> dict[str, str]:
    """Rend la mesure affichée pour chaque colonne qui en a une."""
    lists: list[tuple[str, str]] = re.findall(
        r'<select id="(\w+)" name="\1".*?>(.*?)</select>', html, re.DOTALL
    )
    selected = {
        name: re.search(r'value="(\d+)" selected', options) for name, options in lists
    }
    return {name: match[1] for name, match in selected.items() if match}


def test_weather_form_offers_every_number_measure(filled_client: FlaskClient) -> None:
    html = filled_client.get("/import").text
    form = html.partition('<form method="post" action="/import/weather"')[2]
    assert 'enctype="multipart/form-data"' in form
    assert form.count('<option value="">Ne pas importer</option>') == 7
    assert form.count('<option value="1">météo – température</option>') == 7
    assert form.count('<option value="3">sport – &lt;b&gt;pas&lt;/b&gt;</option>') == 7
    assert "ciel" not in form
    assert "Durée de soleil : sunshine_duration (s)</label>" in form
    assert read_weather_choices(html) == {}


def test_weather_is_saved_and_choices_are_offered_again(
    filled_client: FlaskClient, database_path: Path
) -> None:
    file = make_weather_file(WEATHER_FILE_TITLES, ["2026-03-14", "9000.00", "3"])
    response = submit_weather_file(filled_client, file)
    assert response.status_code == 200
    assert '<h2 class="success">Import terminé</h2>' in response.text
    assert read_table_cells(response.text) == ["Journées", "1", "Valeurs", "2"]
    assert "Rien n'a été écarté." in response.text
    assert read_entry(database_path, date(2026, 3, 14))["values"] == {1: 2.5, 3: 30}
    # Le fichier donne un lieu précis : il n'en reste aucune copie.
    assert list(database_path.parent.iterdir()) == [database_path]
    # Comme après un redémarrage, une nouvelle application lit les mêmes choix.
    new_client = create_app(database_path, lambda: TODAY).test_client()
    for html in (response.text, new_client.get("/import").text):
        assert read_weather_choices(html) == WEATHER_CHOICES


def test_second_weather_file_adds_nothing(filled_client: FlaskClient) -> None:
    for expected in ("1", "0"):
        file = make_weather_file(WEATHER_FILE_TITLES, ["2026-03-14", "", "3"])
        html = submit_weather_file(filled_client, file).text
        assert read_table_cells(html)[1::2] == [expected] * 2
        assert "Rien n'a été écarté." in html


def test_weather_lists_what_is_left_out(filled_client: FlaskClient) -> None:
    titles = [WEATHER_FILE_TITLES[0], "rain_sum (mm)", "precipitation_sum (mm)"]
    file = make_weather_file(
        titles, ["2026-03-14", "<b>", "1", "1"], ["2026-03-15", "3600", "1", "1"]
    )
    html = submit_weather_file(filled_client, file).text
    assert "absentes du fichier : weather_code (wmo code).</p>" in html
    assert "non importées : rain_sum (mm), precipitation_sum (mm).</p>" in html
    assert "Non repris : 2" in html
    assert read_table_cells(html)[4:] == [
        *("2026-03-14", "durée de soleil", "&lt;b&gt;"),
        "« durée de soleil » attend un nombre, comme 12,5 ou -3, et non « &lt;b&gt; ».",
        *("2026-03-15", "toutes", "–"),
        "La journée n&#39;est pas finie : ses valeurs sont des prévisions.",
    ]


def test_weather_refusal_keeps_the_choices_on_screen_only(
    filled_client: FlaskClient, database_path: Path
) -> None:
    saved = {"weather_code": "1"}
    first = make_weather_file(WEATHER_FILE_TITLES, ["2026-03-14", "1", "0"])
    _ = submit_weather_file(filled_client, first, saved)
    fahrenheit = ["temperature_2m_mean (°F)"]
    for file, choices, message in [
        (BytesIO(b"date;pas"), WEATHER_CHOICES, "Le fichier ne vient pas d&#39;Open"),
        (
            make_weather_file(fahrenheit, ["2026-03-13", "50"]),
            {"temperature_2m_mean": "3"},
            "au lieu de « temperature_2m_mean (°C) »",
        ),
    ]:
        response = submit_weather_file(filled_client, file, choices)
        assert response.status_code == 422
        assert "Rien n&#39;a été importé." in response.text
        assert message in response.text
        assert "Import terminé" not in response.text
        assert read_weather_choices(response.text) == choices
        assert read_weather_choices(filled_client.get("/import").text) == saved
    with closing(connect(database_path)) as connection:
        assert list_days(connection) == {date(2026, 3, 14)}


@pytest.mark.parametrize(
    ("choices", "field", "message"),
    [
        ({}, "weather_code", "Choisissez une mesure pour au moins une colonne."),
        (
            {"weather_code": "1", "sunshine_duration": "1"},
            "sunshine_duration",
            "Cette mesure reçoit déjà la colonne « code de temps ».",
        ),
        # La mesure 2 est un texte, et la 99 n'existe pas.
        ({"weather_code": "2"}, "weather_code", "La mesure choisie n&#39;existe plus."),
        (
            {"weather_code": "99"},
            "weather_code",
            "La mesure choisie n&#39;existe plus.",
        ),
    ],
)
def test_weather_explains_wrong_choices_next_to_the_field(
    filled_client: FlaskClient,
    database_path: Path,
    choices: dict[str, str],
    field: str,
    message: str,
) -> None:
    file = make_weather_file(WEATHER_FILE_TITLES, ["2026-03-14", "1", "0"])
    response = submit_weather_file(filled_client, file, choices)
    assert response.status_code == 422
    assert f'<p id="{field}-error" role="alert">{message}</p>' in response.text
    assert response.text.count('role="alert"') == 1
    with closing(connect(database_path)) as connection:
        assert list_days(connection) == set()


def test_weather_needs_a_file(filled_client: FlaskClient) -> None:
    response = submit(filled_client, "/import/weather", **WEATHER_CHOICES)
    assert response.status_code == 422
    message = '<p id="weather-file-error" role="alert">Aucun fichier n&#39;est choisi.'
    assert message in response.text
    assert read_weather_choices(response.text) == WEATHER_CHOICES


def test_weather_explains_a_database_error(
    filled_client: FlaskClient, database_path: Path
) -> None:
    database_path.unlink()
    file = make_weather_file(WEATHER_FILE_TITLES, ["2026-03-14", "1", "0"])
    response = submit_weather_file(filled_client, file)
    assert response.status_code == 500
    assert "La base a refusé l&#39;enregistrement" in response.text
    assert '<a href="/import">Recommencer' in response.text


def test_weather_refuses_other_sites(
    filled_client: FlaskClient, database_path: Path
) -> None:
    file = make_weather_file(WEATHER_FILE_TITLES, ["2026-03-14", "1", "0"])
    response = submit_weather_file(filled_client, file, origin="https://example.com")
    assert response.status_code == 403
    with closing(connect(database_path)) as connection:
        assert list_days(connection) == set()


def test_deleted_measure_is_no_longer_offered_for_the_weather(
    filled_client: FlaskClient,
) -> None:
    file = make_weather_file(WEATHER_FILE_TITLES, ["2026-03-14", "", "0"])
    _ = submit_weather_file(filled_client, file)
    deletion = {"label": "météo – température", "value_count": "0"}
    response = submit(filled_client, "/measures/1/deletion", **deletion)
    assert response.status_code < 400
    html = filled_client.get("/import").text
    assert read_weather_choices(html) == {"weather_code": "3"}


@pytest.fixture
def summary_client(day_client: FlaskClient, database_path: Path) -> FlaskClient:
    with closing(connect(database_path)) as connection:
        _ = connection.executescript(
            """
            INSERT INTO measure (id, group_id, name, position, value_type, decimals)
            VALUES (10, 2, 'pluie', 2, 'number', 0);
            INSERT INTO measure_summary (measure_id, summary_type)
            VALUES (1, 'mean'), (1, 'max'), (1, 'weighted_mean'), (9, 'change');
            UPDATE measure SET weight_id = 9 WHERE id = 1;
            """
        )
    return day_client


def read_checkboxes(html: str) -> list[tuple[str, bool]]:
    """Rend le libellé de chaque case, et si elle est cochée."""
    boxes: list[tuple[str, str]] = re.findall(
        r'<input type="checkbox" [^>]*aria-label="(.*?)"( checked)?>', html
    )
    return [(label, bool(checked)) for label, checked in boxes]


def read_options(html: str) -> list[str]:
    """Rend les choix d'une liste, avec une étoile devant celui qui est retenu."""
    options: list[tuple[str, str]] = re.findall(
        r"<option [^>]*?( selected)?>(.*?)</option>", html
    )
    return [f"*{name}" if selected else name for selected, name in options]


def read_lists(html: str) -> dict[str, list[str]]:
    lists: list[tuple[str, str]] = re.findall(
        r'<select [^>]*aria-label="(.*?)">(.*?)</select>', html, re.DOTALL
    )
    return {label: read_options(options) for label, options in lists}


def test_measures_leads_to_the_choices(client: FlaskClient) -> None:
    html = client.get("/measures").text
    assert '<a href="/measure-settings">Modifier les mesures</a>' in html
    assert '<a href="/summary-choices">Choix des résumés</a>' in html
    assert '<a href="/color-choices">Choix des couleurs</a>' in html


@pytest.mark.parametrize("page", ["/summary-choices", "/color-choices"])
def test_choices_show_number_measures_in_order(
    summary_client: FlaskClient, page: str
) -> None:
    response = summary_client.get(page)
    assert response.status_code == 200
    # « jeux » n'a aucune mesure, et « ciel » est un texte. « pluie », dans le groupe
    # « météo », n'est plus suivie.
    assert re.findall(r'<th scope="row.*?>(.*?)</th>', response.text) == [
        *("sport", "&lt;b&gt;pas&lt;/b&gt;", "pluie"),
        *("météo", "température", "pluie"),
    ]


def test_summary_choices_shows_saved_summaries(summary_client: FlaskClient) -> None:
    boxes = read_checkboxes(summary_client.get("/summary-choices").text)
    assert boxes[8:12] == [
        ("météo – température : moyenne", True),
        ("météo – température : minimum", False),
        ("météo – température : maximum", True),
        ("météo – température : progression", False),
    ]
    assert [label for label, is_checked in boxes if is_checked] == [
        "météo – température : moyenne",
        "météo – température : maximum",
        "météo – pluie : progression",
    ]


def test_weights_name_their_group_and_leave_out_the_measure_itself(
    summary_client: FlaskClient,
) -> None:
    pas, rain = "sport – &lt;b&gt;pas&lt;/b&gt;", "sport – pluie"
    temperature, old_rain = "météo – température", "météo – pluie"
    suffix = " : moyenne pondérée par"
    assert read_lists(summary_client.get("/summary-choices").text) == {
        pas + suffix: ["aucune", rain, temperature, old_rain],
        rain + suffix: ["aucune", pas, temperature, old_rain],
        temperature + suffix: ["aucune", pas, rain, "*" + old_rain],
        old_rain + suffix: ["aucune", pas, rain, temperature],
    }


@pytest.mark.parametrize("page", ["/summary-choices", "/color-choices"])
def test_choices_invite_to_create_a_number_measure(
    client: FlaskClient, database_path: Path, page: str
) -> None:
    with closing(connect(database_path)) as connection:
        create_group(connection, "météo")
    fields = {"group_id": "1", "name": "ciel", "value_type": "text"}
    assert submit(client, "/measures", **fields).status_code == 303
    html = client.get(page).text
    assert "Aucune mesure de type nombre n'existe." in html
    assert '<a href="/measures">Créez-en une</a>' in html
    assert "<table>" not in html


CHOICES_SAVED = "Choix enregistrés."


def read_choices(database_path: Path) -> dict[int, SummaryChoice]:
    with closing(connect(database_path)) as connection:
        return list_summary_choices(connection)


def test_submit_summary_choices_saves_the_whole_table(
    summary_client: FlaskClient, database_path: Path
) -> None:
    assert CHOICES_SAVED not in summary_client.get("/summary-choices").text
    fields = {
        # « température » perd ses résumés et son poids, « pas » en reçoit.
        **{"mean-3": "on", "change-3": "on", "weight-3": "10"},
        **{"weight-1": "", "weight-9": "", "max-10": "on", "weight-10": "3"},
    }
    response = submit(summary_client, "/summary-choices", **fields)
    assert (response.status_code, response.location) == (
        303,
        "/summary-choices?saved=1",
    )
    expected: dict[int, SummaryChoice] = {
        1: {"summary_types": set(), "weight_id": None},
        3: {"summary_types": {"mean", "change"}, "weight_id": 10},
        9: {"summary_types": set(), "weight_id": None},
        10: {"summary_types": {"max"}, "weight_id": 3},
    }
    assert read_choices(database_path) == expected
    html = summary_client.get("/summary-choices?saved=1").text
    assert CHOICES_SAVED in html
    assert [label for label, is_checked in read_checkboxes(html) if is_checked] == [
        "sport – &lt;b&gt;pas&lt;/b&gt; : moyenne",
        "sport – &lt;b&gt;pas&lt;/b&gt; : progression",
        "sport – pluie : maximum",
    ]


def test_submit_summary_choices_explains_refusal_and_keeps_input(
    summary_client: FlaskClient, database_path: Path
) -> None:
    before = read_choices(database_path)
    # « ciel », la mesure 2, est un texte. « pluie », la mesure 9, n'est pas envoyée.
    fields = {
        **{"min-1": "on", "weight-1": "2"},
        **{"weight-3": "1", "max-10": "on", "weight-10": ""},
    }
    response = submit(summary_client, "/summary-choices", **fields)
    assert response.status_code == 422
    assert "Rien n'a été enregistré" in response.text
    assert CHOICES_SAVED not in response.text
    message = (
        "« météo – température » : la mesure choisie comme poids est de type texte."
    )
    assert f'<p id="weight-1-error" role="alert">{message}</p>' in response.text
    assert response.text.count('aria-invalid="true"') == 1
    boxes = read_checkboxes(response.text)
    assert [label for label, is_checked in boxes if is_checked] == [
        "sport – pluie : maximum",
        "météo – température : minimum",
        "météo – pluie : progression",
    ]
    assert '<option value="1" selected>météo – température</option>' in response.text
    assert read_choices(database_path) == before


def test_submit_summary_choices_leaves_a_new_measure_alone(
    summary_client: FlaskClient, database_path: Path
) -> None:
    before = read_choices(database_path)
    fields = {"weight-1": "", "weight-3": "", "weight-10": ""}
    assert submit(summary_client, "/summary-choices", **fields).status_code == 303
    assert read_choices(database_path)[9] == before[9]


def test_submit_summary_choices_refuses_other_sites(
    summary_client: FlaskClient, database_path: Path
) -> None:
    before = read_choices(database_path)
    response = summary_client.post(
        "/summary-choices",
        data={"weight-1": ""},
        headers={"Origin": "https://example.com"},
    )
    assert response.status_code == 403
    assert read_choices(database_path) == before


def test_only_refused_summary_choices_are_marked_unsaved(
    summary_client: FlaskClient,
) -> None:
    assert "data-unsaved" not in summary_client.get("/summary-choices").text
    response = submit(summary_client, "/summary-choices", **{"weight-1": "1"})
    assert "data-unsaved" in response.text


def test_each_column_has_its_button(summary_client: FlaskClient) -> None:
    html = summary_client.get("/summary-choices").text
    buttons: list[str] = re.findall(
        r'<button type="button" [^>]*data-summary-type="(.*?)"', html
    )
    assert buttons == ["mean", "min", "max", "change"]
    assert '<script src="/static/summary_choices.js"></script>' in html
    assert summary_client.get("/static/summary_choices.js").status_code == 200


@pytest.mark.parametrize(
    "url",
    ["/days/2026-03-14", "/measure-settings", "/summary-choices", "/color-choices"],
)
def test_page_warns_before_losing_changes(
    summary_client: FlaskClient, url: str
) -> None:
    page = summary_client.get(url).text
    # Le script cherche le formulaire à son chargement, et n'en surveille qu'un.
    form, script = (
        page.index('method="post"'),
        page.index("/static/unsaved_changes.js"),
    )
    assert form < script
    assert page.count('method="post"') == 1
    assert "data-saved" not in page
    assert " data-saved>" in summary_client.get(f"{url}?saved=1").text
    assert summary_client.get("/static/unsaved_changes.js").status_code == 200


def read_colors(database_path: Path) -> dict[int, ColorChoice]:
    with closing(connect(database_path)) as connection:
        return list_color_choices(connection)


def read_thresholds(database_path: Path) -> dict[int, tuple[float | None, ...]]:
    with closing(connect(database_path)) as connection:
        thresholds = list_thresholds(connection)
    return {
        id: (
            numbers["low_threshold"],
            numbers["middle_threshold"],
            numbers["high_threshold"],
        )
        for id, numbers in thresholds.items()
    }


def make_color_fields(
    id: int,
    low: str,
    middle: str,
    high: str,
    thresholds: tuple[str, str, str] = ("", "", ""),
) -> dict[str, str]:
    texts = [low, middle, high, *thresholds]
    positions = [*COLOR_THRESHOLDS, *COLOR_THRESHOLDS.values()]
    return {
        f"{position}-{id}": text
        for position, text in zip(positions, texts, strict=True)
    }


def read_threshold_fields(html: str) -> dict[str, str]:
    """Rend le contenu des champs de nombre remplis, par nom de champ."""
    fields: list[tuple[str, str]] = re.findall(
        r'<input id="\w+_threshold-\d+" name="(.*?)" value="([^"]+)"', html
    )
    return dict(fields)


def test_colors_are_white_at_first(summary_client: FlaskClient) -> None:
    lists = read_lists(summary_client.get("/color-choices").text)
    assert list(lists)[:3] == [
        "sport – &lt;b&gt;pas&lt;/b&gt; : valeurs basses",
        "sport – &lt;b&gt;pas&lt;/b&gt; : milieu",
        "sport – &lt;b&gt;pas&lt;/b&gt; : valeurs hautes",
    ]
    # Sans choix retenu, le navigateur montre le premier.
    colors = ["blanc", "rouge", "orange", "jaune", "vert", "bleu", "gris"]
    assert list(lists.values()) == [colors] * 12


def test_submit_color_choices_saves_the_whole_table(
    summary_client: FlaskClient, database_path: Path
) -> None:
    page = "/color-choices"
    assert CHOICES_SAVED not in summary_client.get(page).text
    before = read_colors(database_path)
    fields = make_color_fields(1, "red", "", "green") | make_color_fields(
        3, "", "blue", "yellow"
    )
    response = submit(summary_client, page, **fields)
    assert (response.status_code, response.location) == (303, f"{page}?saved=1")
    # Les autres mesures, comme celle qui serait créée entre-temps, ne changent pas.
    changes: dict[int, ColorChoice] = {
        1: {"low_color": "red", "middle_color": None, "high_color": "green"},
        3: {"low_color": None, "middle_color": "blue", "high_color": "yellow"},
    }
    assert read_colors(database_path) == before | changes
    html = summary_client.get(f"{page}?saved=1").text
    assert CHOICES_SAVED in html
    chosen = {
        label: option[1:]
        for label, options in read_lists(html).items()
        for option in options
        if option.startswith("*")
    }
    assert chosen == {
        "sport – &lt;b&gt;pas&lt;/b&gt; : milieu": "bleu",
        "sport – &lt;b&gt;pas&lt;/b&gt; : valeurs hautes": "jaune",
        "météo – température : valeurs basses": "rouge",
        "météo – température : valeurs hautes": "vert",
    }


def test_submit_color_choices_explains_refusal_and_keeps_input(
    summary_client: FlaskClient, database_path: Path
) -> None:
    before = read_colors(database_path)
    fields = make_color_fields(1, "red", "violet", "") | make_color_fields(
        3, "", "", "blue"
    )
    response = submit(summary_client, "/color-choices", **fields)
    assert response.status_code == 422
    assert "Rien n'a été enregistré" in response.text
    assert CHOICES_SAVED not in response.text
    assert " data-unsaved>" in response.text
    message = (
        "« météo – température », milieu : la couleur « violet » n&#39;existe pas."
    )
    assert f'<p id="middle_color-1-error" role="alert">{message}</p>' in response.text
    assert response.text.count('aria-invalid="true"') == 1
    assert re.findall(r'<option value="(\w+)" selected>', response.text) == [
        "blue",
        "red",
    ]
    assert read_colors(database_path) == before


def test_submit_color_choices_saves_thresholds(
    summary_client: FlaskClient, database_path: Path
) -> None:
    page = "/color-choices"
    before = read_thresholds(database_path)
    # La mesure 3 reste blanche : ses nombres serviront avec une couleur.
    fields = make_color_fields(
        1, "red", "", "green", ("-1.50", " 0,3", "123456789,012345")
    ) | make_color_fields(3, "", "", "", ("", "12000", ""))
    response = submit(summary_client, page, **fields)
    assert (response.status_code, response.location) == (303, f"{page}?saved=1")
    changes = {1: (-1.5, 0.3, 123456789.012345), 3: (None, 12000, None)}
    assert read_thresholds(database_path) == before | changes
    html = summary_client.get(page).text
    assert read_threshold_fields(html) == {
        "low_threshold-1": "-1,5",
        "middle_threshold-1": "0,3",
        "high_threshold-1": "123456789,012345",
        "middle_threshold-3": "12000",
    }
    # Renvoyer la page telle qu'elle est affichée ne change rien.
    colors = read_colors(database_path)
    shown = make_color_fields(1, "red", "", "green") | make_color_fields(3, "", "", "")
    shown |= read_threshold_fields(html)
    assert submit(summary_client, page, **shown).status_code == 303
    assert read_thresholds(database_path) == before | changes
    assert read_colors(database_path) == colors
    # Un champ vidé rend la mesure au calcul automatique.
    fields = make_color_fields(1, "red", "", "green", ("", " ", "8"))
    assert submit(summary_client, page, **fields).status_code == 303
    assert read_thresholds(database_path)[1] == (None, None, 8)


def read_automatic_labels(html: str) -> dict[str, tuple[str, str]]:
    """Rend le nom annoncé et le texte gris de chaque champ de nombre.

    Le texte gris peut être coupé à l'écran : il doit se retrouver au survol.
    """
    fields: list[tuple[str, str, str]] = re.findall(
        r'<input id="(\w+_threshold-\d+)" [^>]*'
        + r'placeholder="(.*?)" title="\2" aria-label="(.*?)"',
        html,
    )
    return {id: (label, placeholder) for id, placeholder, label in fields}


def test_empty_threshold_shows_the_automatic_number(
    results_client: FlaskClient,
) -> None:
    page = "/color-choices"
    # « température » vaut -3 et 12,55 ; « pluie », la mesure 10, n'a aucune valeur.
    labels = read_automatic_labels(results_client.get(page).text)
    assert len(labels) == 12
    name = "météo – température"
    assert [labels[f"{position}_threshold-1"] for position in ("low", "middle")] == [
        (f"{name} : valeurs basses, nombre (auto : -3)", "auto : -3"),
        (f"{name} : milieu, nombre (auto : 4,775)", "auto : 4,775"),
    ]
    assert labels["high_threshold-10"][1] == "auto : –"
    # Le milieu suit l'extrême fixé, même si la mesure est blanche.
    fields = make_color_fields(1, "", "", "", ("10,55", "", ""))
    assert submit(results_client, page, **fields).status_code == 303
    labels = read_automatic_labels(results_client.get(page).text)
    shown = [labels[f"{position}_threshold-1"][1] for position in ("low", "middle")]
    assert shown == ["auto : -3", "auto : 11,55"]


@pytest.mark.parametrize(
    ("thresholds", "field", "message"),
    [
        (
            ("6", "12;5", "8"),
            "middle_threshold-1",
            "« météo – température, milieu » attend un nombre, comme 12,5 ou -3, "
            + "et non « 12;5 ».",
        ),
        (
            ("6", "7", "7"),
            "high_threshold-1",
            "« météo – température, valeurs hautes » : 7 doit être plus grand que 7, "
            + "le nombre fixé pour « milieu ».",
        ),
    ],
)
def test_submit_color_choices_refuses_wrong_thresholds(
    summary_client: FlaskClient,
    database_path: Path,
    thresholds: tuple[str, str, str],
    field: str,
    message: str,
) -> None:
    before = read_colors(database_path), read_thresholds(database_path)
    typed = make_color_fields(1, "red", "", "", thresholds) | make_color_fields(
        3, "", "", "blue", ("", "", "9.50")
    )
    # La mesure 3 est acceptable : elle n'est pourtant pas enregistrée.
    response = submit(summary_client, "/color-choices", **typed)
    assert response.status_code == 422
    assert "Rien n'a été enregistré" in response.text
    assert " data-unsaved>" in response.text
    assert f'<p id="{field}-error" role="alert">{message}</p>' in response.text
    assert response.text.count('aria-invalid="true"') == 1
    assert read_threshold_fields(response.text) == {
        name: text for name, text in typed.items() if "threshold" in name and text
    }
    assert re.findall(r'<option value="(\w+)" selected>', response.text) == [
        "blue",
        "red",
    ]
    assert (read_colors(database_path), read_thresholds(database_path)) == before


def test_submit_color_choices_refuses_an_incomplete_measure(
    summary_client: FlaskClient, database_path: Path
) -> None:
    before = read_colors(database_path)
    response = submit(summary_client, "/color-choices", **{"low_color-1": "red"})
    assert response.status_code == 400
    assert read_colors(database_path) == before


def test_submit_color_choices_refuses_other_sites(
    summary_client: FlaskClient, database_path: Path
) -> None:
    before = read_colors(database_path)
    response = summary_client.post(
        "/color-choices",
        data=make_color_fields(1, "red", "", ""),
        headers={"Origin": "https://example.com"},
    )
    assert response.status_code == 403
    assert read_colors(database_path) == before


@pytest.fixture
def results_client(summary_client: FlaskClient, database_path: Path) -> FlaskClient:
    """Ajoute des journées à celle du 14 mars 2026, où « pas » vaut 0."""
    with closing(connect(database_path)) as connection:
        _ = connection.executescript(
            """
            INSERT INTO measure_summary (measure_id, summary_type)
            VALUES (3, 'min'), (3, 'change');
            INSERT INTO daily_entry (day)
            VALUES ('2024-12-30'), ('2025-01-05'), ('2025-06-10');
            INSERT INTO daily_comment (day, category, comment, position)
            VALUES ('2025-06-10', 'positive', 'vacances', 1);
            INSERT INTO daily_value (measure_id, value_type, day, number_value)
            VALUES
                (3, 'number', '2024-12-30', 1200), (3, 'number', '2025-01-05', 1230),
                (1, 'number', '2025-01-05', -3), (9, 'number', '2025-01-05', 2);
            """
        )
    return summary_client


COMMENT_BUTTON = re.compile(r" ?<button (.*?)>(.*?)</button>", re.DOTALL)
COMMENT_ROW = re.compile(
    r'<tr id="([^"]*)" class="comments"(.*?)>(.*?)</tr>', re.DOTALL
)


def drop_comments(html: str) -> str:
    return COMMENT_BUTTON.sub("", COMMENT_ROW.sub("", html))


def read_text(html: str) -> str:
    """Rend le texte d'un morceau de page, avec une seule espace entre les mots."""
    return " ".join(unescape(re.sub(r"<.*?>", " ", html)).split())


def read_comment_buttons(html: str) -> dict[str, tuple[str, str]]:
    """Rend l'état et le texte de chaque bouton, par identifiant de ligne ouverte."""
    body = html.partition("<tbody>")[2]
    buttons: dict[str, tuple[str, str]] = {}
    for attributes, content in cast(
        list[tuple[str, str]], COMMENT_BUTTON.findall(body)
    ):
        values = dict(
            cast(list[tuple[str, str]], re.findall(r'(\S+)="(.*?)"', attributes))
        )
        text = read_text(content)
        buttons[values["aria-controls"]] = (values["aria-expanded"], text)
    return buttons


def read_comment_rows(html: str) -> dict[str, str]:
    """Rend le contenu de chaque ligne de commentaires, toutes masquées."""
    rows = cast(list[tuple[str, str, str]], COMMENT_ROW.findall(html))
    assert all(state == " hidden" for _, state, _ in rows)
    return {id: content for id, _, content in rows}


def read_rows(html: str) -> list[list[str]]:
    """Rend le nom de chaque période, sans ses balises, puis ses résultats.

    Ses commentaires sont rendus par `read_comment_buttons` et `read_comment_rows`.
    """
    body = drop_comments(html.partition("<tbody>")[2])
    rows: list[str] = re.findall(r"<tr.*?>(.*?)</tr>", body, re.DOTALL)
    cells: list[list[str]] = [
        re.findall(r"<t[hd].*?>(.*?)</t[hd]>", row, re.DOTALL) for row in rows
    ]
    return [[re.sub(r"</?small.*?>", "", cell) for cell in row] for row in cells]


@pytest.mark.parametrize("view", ["day", "week", "month", "year"])
def test_summaries_lead_to_each_view(client: FlaskClient, view: str) -> None:
    html = client.get(f"/summaries/{view}").text.partition("<main>")[2]
    links: list[tuple[str, str, str]] = re.findall(
        r'<a href="/summaries/(\w+)"( aria-current="page")?>(.*?)</a>', html
    )
    assert [(url, label) for url, _, label in links] == [
        ("day", "Jours"),
        ("week", "Semaines"),
        ("month", "Mois"),
        ("year", "Années"),
    ]
    assert [url for url, current, _ in links if current] == [view]


@pytest.mark.parametrize("view", ["day", "week", "month", "year"])
def test_each_view_highlights_the_pointed_column(
    results_client: FlaskClient, view: str
) -> None:
    html = results_client.get(f"/summaries/{view}").text
    assert '<script src="/static/pointed_column.js"></script>' in html
    assert results_client.get("/static/pointed_column.js").status_code == 200


def test_summaries_have_one_column_per_chosen_summary(
    results_client: FlaskClient,
) -> None:
    head = results_client.get("/summaries/week").text.partition("<tbody>")[0]
    # « ciel » est un texte, et la mesure « pluie » du groupe « sport » n'a pas de
    # résumé. L'autre « pluie » n'est plus suivie.
    spans = r'colspan="(\d+)" class="spanning"><span>(.*?)</span></th>'
    assert re.findall(spans, head) == [
        *[("2", "sport"), ("4", "météo")],
        *[("2", "&lt;b&gt;pas&lt;/b&gt;"), ("3", "température (°C)"), ("1", "pluie")],
    ]
    assert re.findall(r'<th scope="col">(.*?)</th>', head) == [
        *("minimum", "progression"),
        *("moyenne", "maximum", "moyenne pondérée"),
        "progression",
    ]


def test_periods_have_no_comment_of_their_own(results_client: FlaskClient) -> None:
    for view in ("week", "month", "year"):
        head = results_client.get(f"/summaries/{view}").text.partition("<tbody>")[0]
        assert re.findall(r'rowspan="3".*?>(.*?)</th>', head) == ["Période"]
    url = "/period-comments/year/2025-01-01"
    assert results_client.get(url).status_code == 404
    assert submit(results_client, url, comment="calme").status_code == 404


def comment_days(
    client: FlaskClient, days: Iterable[date], positive: str = "", negative: str = ""
) -> None:
    fields = {"positive-comments": positive, "negative-comments": negative}
    for day in days:
        assert submit_day(client, day.isoformat(), **fields).status_code == 303


@pytest.mark.parametrize(
    ("view", "expected"),
    [
        (
            # Le lundi est en 2024, mais la semaine est affichée en 2025.
            "week/2025",
            {
                "comments-2025-06-09": ("2025-S24", "Positif : +1", "Négatif : −0"),
                "comments-2024-12-30": ("2025-S01", "Positif : +1", "Négatif : −3"),
            },
        ),
        (
            "month",
            {
                "comments-2025-06-01": ("2025-06", "Positif : +1", "Négatif : −0"),
                "comments-2025-01-01": ("2025-01", "Positif : +0", "Négatif : −2"),
                "comments-2024-12-01": ("2024-12", "Positif : +1", "Négatif : −1"),
            },
        ),
        (
            "year",
            {
                "comments-2025-01-01": ("2025", "Positif : +1", "Négatif : −2"),
                "comments-2024-01-01": ("2024", "Positif : +1", "Négatif : −1"),
            },
        ),
    ],
)
def test_only_commented_periods_have_a_button_with_exact_counts(
    results_client: FlaskClient, view: str, expected: dict[str, tuple[str, str, str]]
) -> None:
    # Cette journée garde ses valeurs, mais plus aucun commentaire.
    comment_days(results_client, [date(2026, 3, 14)])
    comment_days(results_client, [date(2024, 12, 30)], "neige", "genou")
    comment_days(results_client, [date(2025, 1, 5)], negative="genou\npluie")
    html = results_client.get(f"/summaries/{view}").text
    assert read_comment_buttons(html) == {
        id: ("false", f"Commentaires de {name}, {positive} {negative}")
        for id, (name, positive, negative) in expected.items()
    }
    # Chaque bouton ouvre sa ligne, juste sous celle de la période.
    assert list(read_comment_rows(html)) == list(expected)
    for id in expected:
        button = html.index(f'aria-controls="{id}"')
        assert html.index("<tr", button) == html.index(f'<tr id="{id}"')


def test_period_comments_are_gathered_under_their_row(
    results_client: FlaskClient,
) -> None:
    comment_days(results_client, [date(2025, 6, 12)], "", "pluie")
    comment_days(results_client, [date(2025, 6, 9), date(2025, 6, 11)], "", "genou")
    html = results_client.get("/summaries/week/2025").text
    row = read_comment_rows(html)["comments-2025-06-09"]
    positive, negative = row.split("<section>")[1:]
    assert read_text(positive) == "Positif vacances 1 journée 2025-06-10"
    assert read_text(negative) == (
        "Négatif genou 2 journées 2025-06-11 , 2025-06-09 pluie 1 journée 2025-06-12"
    )
    assert '<a href="/days/2025-06-11">2025-06-11</a>' in negative
    # La case couvre toutes les colonnes, dont celle de la période.
    columns = len(read_rows(html)[0])
    assert f'<td colspan="{columns}">' in row


def test_empty_comment_list_is_not_shown(results_client: FlaskClient) -> None:
    html = results_client.get("/summaries/week/2025").text
    row = read_comment_rows(html)["comments-2025-06-09"]
    assert re.findall("<h2>(.*?)</h2>", row) == ["Positif"]


def test_many_days_of_a_comment_are_folded(results_client: FlaskClient) -> None:
    days = [date(2025, 1, day) for day in range(1, 9)]
    comment_days(results_client, days, "mer", "genou")
    # « mer » revient sur 7 journées, et « genou » sur 8.
    comment_days(results_client, days[:1], "", "genou")
    html = results_client.get("/summaries/month").text
    positive, negative = read_comment_rows(html)["comments-2025-01-01"].split(
        "<section>"
    )[1:]
    assert "<details>" not in positive
    assert positive.count("<a ") == 7
    summary, _, links = negative.partition("<details><summary>")[2].partition(
        "</summary>"
    )
    assert read_text(summary) == "genou 8 journées"
    assert links.partition("</details>")[0].count("<a ") == 8


def test_period_comment_is_shown_as_typed(results_client: FlaskClient) -> None:
    comment_days(results_client, [date(2025, 1, 5)], 'a < b  "c" <b>d</b>')
    html = results_client.get("/summaries/year").text
    row = read_comment_rows(html)["comments-2025-01-01"]
    texts: list[str] = re.findall(r'<span class="comment">(.*?)</span>', row)
    assert 'a < b  "c" <b>d</b>' in map(unescape, texts)
    assert "<b>" not in row


def test_period_comments_follow_corrections(results_client: FlaskClient) -> None:
    comment_days(results_client, [date(2025, 6, 10)], "", "retour")
    html = results_client.get("/summaries/week/2025").text
    row = read_comment_rows(html)["comments-2025-06-09"]
    assert read_text(row) == "Négatif retour 1 journée 2025-06-10"


@pytest.mark.parametrize("view", ["day", "week", "month", "year"])
def test_comment_script_is_served(results_client: FlaskClient, view: str) -> None:
    comment_days(results_client, [date(2026, 3, 14)], "mer")
    html = results_client.get(f"/summaries/{view}").text
    # Le script cherche le tableau à son chargement.
    assert html.index("</table>") < html.index('<script src="/static/comments.js">')
    assert results_client.get("/static/comments.js").status_code == 200


def test_summaries_highlight_only_the_incomplete_period(
    results_client: FlaskClient,
) -> None:
    html = results_client.get("/summaries/week").text
    assert html.count('<small class="warning">(incomplète)</small>') == 1


def test_summaries_open_on_the_weeks_of_the_latest_year(
    results_client: FlaskClient,
) -> None:
    html = results_client.get("/summaries/week").text
    assert html == results_client.get("/summaries/week/2026").text
    # La progression part de la dernière valeur de 2025, qui n'est pas affichée.
    assert read_rows(html) == [
        [
            "2026-S11 (incomplète) du 9 au 15 mars 2026",
            *("0,0", "-1230,0", "13", "13", "–", "–"),
        ]
    ]


def test_summaries_show_weeks_latest_first(results_client: FlaskClient) -> None:
    none = "–"
    assert read_rows(results_client.get("/summaries/week/2025").text) == [
        # Cette semaine n'a qu'un commentaire.
        ["2025-S24 du 9 au 15 juin 2025", *[none] * 6],
        [
            "2025-S01 du 30 décembre 2024 au 5 janvier 2025",
            *("1200,0", none, "-3", "-3", "-3", none),
        ],
    ]


@pytest.mark.parametrize(
    ("period_type", "expected"),
    [
        (
            "month",
            [
                ["2026-03 (incomplète)", "0,0", "-1230,0"],
                ["2025-06", "–", "–"],
                ["2025-01", "1230,0", "+30,0"],
                ["2024-12", "1200,0", "–"],
            ],
        ),
        (
            "year",
            [
                ["2026 (incomplète)", "0,0", "-1230,0"],
                ["2025", "1230,0", "+30,0"],
                ["2024", "1200,0", "–"],
            ],
        ),
    ],
)
def test_summaries_show_months_and_years(
    results_client: FlaskClient, period_type: str, expected: list[list[str]]
) -> None:
    rows = read_rows(results_client.get(f"/summaries/{period_type}").text)
    assert [row[:3] for row in rows] == expected


def test_summaries_lead_to_the_weeks_of_each_year(results_client: FlaskClient) -> None:
    # Le 30 décembre 2024 est dans la semaine 2025-S01 : 2024 n'a aucune semaine.
    html = results_client.get("/summaries/week/2025").text
    assert read_years(html, "week") == [("2026", ""), ("2025", ' aria-current="page"')]
    for view in ("month", "year"):
        html = results_client.get(f"/summaries/{view}").text
        assert "Année affichée" not in html


@pytest.mark.parametrize("year", ["2024", "0", "10000"])
def test_summaries_of_a_year_without_any_week(
    results_client: FlaskClient, year: str
) -> None:
    html = results_client.get(f"/summaries/week/{year}").text
    assert f"Aucune journée n'est enregistrée en {year}." in html
    assert [current for _, current in read_years(html, "week")] == ["", ""]
    assert "<table" not in html


@pytest.mark.parametrize("url", ["week/hier", "month/2025", "year/2025"])
def test_only_weeks_are_shown_by_year(client: FlaskClient, url: str) -> None:
    assert client.get(f"/summaries/{url}").status_code == 404


def test_summaries_follow_corrections_and_choices(results_client: FlaskClient) -> None:
    fields = {"measure-3": "1000", "measure-1": "-3"}
    assert submit_day(results_client, "2025-01-05", **fields).status_code == 303
    choices = {"weight-3": "", "min-3": "on", "max-3": "on", "weight-1": ""}
    assert submit(results_client, "/summary-choices", **choices).status_code == 303
    rows = read_rows(results_client.get("/summaries/week/2025").text)
    # « pluie », absente du formulaire, garde sa progression.
    assert rows[-1][1:] == ["1000,0", "1200,0", "–"]


def test_summaries_say_what_is_missing(filled_client: FlaskClient) -> None:
    html = filled_client.get("/summaries/week").text
    assert '<a href="/summary-choices">Choisissez-en</a>' in html
    assert '<a href="/days">Saisissez-en une</a>' in html
    assert '<a href="/import">importez un tableur</a>' in html
    day = submit_day(filled_client, "2026-03-14", **{"measure-1": "5"})
    assert day.status_code == 303
    html = filled_client.get("/summaries/week").text
    assert "Aucun résumé n'est choisi." in html
    assert "Aucune journée" not in html
    assert "<table" not in html


def test_summaries_need_a_choice_even_without_any_day(
    filled_client: FlaskClient,
) -> None:
    choices = {"weight-1": "", "mean-1": "on"}
    assert submit(filled_client, "/summary-choices", **choices).status_code == 303
    html = filled_client.get("/summaries/week").text
    assert "Aucun résumé n'est choisi." not in html
    assert "Aucune journée n'est enregistrée." in html
    assert "<table" not in html


def test_unknown_period_type_is_not_found(client: FlaskClient) -> None:
    assert client.get("/summaries/decade").status_code == 404


def test_day_values_have_one_column_per_number_measure(
    results_client: FlaskClient,
) -> None:
    head = results_client.get("/summaries/day").text.partition("<tbody>")[0]
    spans = r'colspan="(\d+)" class="spanning"><span>(.*?)</span></th>'
    assert re.findall(spans, head) == [("2", "sport"), ("2", "météo")]
    # « ciel » est un texte. La « pluie » du groupe « sport » n'a pas de résumé, et
    # l'autre n'est plus suivie.
    assert re.findall(r'<th scope="col">(.*?)</th>', head) == [
        *("&lt;b&gt;pas&lt;/b&gt;", "pluie"),
        *("température (°C)", "pluie"),
    ]


def test_day_values_show_the_latest_year_as_typed(results_client: FlaskClient) -> None:
    # Un commentaire seul : sa journée a une ligne, sans valeur.
    comment = {"negative-comments": "repos"}
    assert submit_day(results_client, "2026-01-01", **comment).status_code == 303
    # « température » n'affiche aucune décimale dans ses résumés.
    fields = {"measure-1": "7,25", "measure-3": "0"}
    assert submit_day(results_client, "2026-03-15", **fields).status_code == 303
    assert read_rows(results_client.get("/summaries/day").text) == [
        [
            '<a href="/days/2026-03-15">2026-03-15</a> dimanche',
            *("0", "–", "7,25", "–"),
        ],
        ['<a href="/days/2026-03-14">2026-03-14</a> samedi', *("0", "–", "12,55", "–")],
        ['<a href="/days/2026-01-01">2026-01-01</a> jeudi', *["–"] * 4],
    ]


def test_day_values_follow_corrections(results_client: FlaskClient) -> None:
    fields = {"measure-1": "-3", "measure-3": ""}
    assert submit_day(results_client, "2026-03-14", **fields).status_code == 303
    html = results_client.get("/summaries/day").text
    assert [row[1:] for row in read_rows(html)] == [["–", "–", "-3", "–"]]
    # Un lecteur d'écran annonce la journée de chaque valeur.
    assert html.count('<th scope="row"') == 1


def test_only_commented_days_have_a_button_with_exact_counts(
    results_client: FlaskClient,
) -> None:
    # La première journée n'a aucune valeur, et la dernière aucun commentaire.
    comment_days(results_client, [date(2026, 1, 1)], "mer\nlecture", "genou")
    comment_days(results_client, [date(2026, 3, 13)], negative="pluie")
    comment_days(results_client, [date(2026, 3, 14)])
    html = results_client.get("/summaries/day").text
    assert read_comment_buttons(html) == {
        "comments-2026-03-13": (
            "false",
            "Commentaires de 2026-03-13, Positif : +0 Négatif : −1",
        ),
        "comments-2026-01-01": (
            "false",
            "Commentaires de 2026-01-01, Positif : +2 Négatif : −1",
        ),
    }
    # Chaque bouton ouvre sa ligne, juste sous celle de la journée.
    rows = read_comment_rows(html)
    assert list(rows) == ["comments-2026-03-13", "comments-2026-01-01"]
    for id in rows:
        button = html.index(f'aria-controls="{id}"')
        assert html.index("<tr", button) == html.index(f'<tr id="{id}"')
    # La case couvre toutes les colonnes, dont celle de la journée.
    columns = len(read_rows(html)[0])
    assert all(f'<td colspan="{columns}">' in row for row in rows.values())


def test_day_comments_keep_their_order_without_count_or_date(
    results_client: FlaskClient,
) -> None:
    day = date(2026, 3, 14)
    comment_days(results_client, [day], "vélo\nmer\nlecture", 'pluie\na < b  "c"')
    row = read_comment_rows(results_client.get("/summaries/day").text)[
        "comments-2026-03-14"
    ]
    positive, negative = row.split("<section>")[1:]
    assert read_text(positive) == "Positif vélo mer lecture"
    texts: list[str] = re.findall(r'<span class="comment">(.*?)</span>', negative)
    assert list(map(unescape, texts)) == ["pluie", 'a < b  "c"']
    assert "<a " not in row


def test_empty_comment_list_of_a_day_is_not_shown(results_client: FlaskClient) -> None:
    html = results_client.get("/summaries/day/2025").text
    row = read_comment_rows(html)["comments-2025-06-10"]
    assert read_text(row) == "Positif vacances"


def read_years(html: str, view: str = "day") -> list[tuple[str, str]]:
    """Rend l'adresse de chaque année proposée, et si elle est affichée."""
    return re.findall(
        rf'<a href="/summaries/{view}/(\d+)"( aria-current="page")?>\1</a>', html
    )


@pytest.mark.parametrize(
    ("year", "days"),
    [
        ("2026", ["2026-03-14"]),
        # La semaine 2025-S01 commence le 30 décembre 2024.
        ("2025", ["2025-06-10", "2025-01-05"]),
        ("2024", ["2024-12-30"]),
    ],
)
def test_day_values_lead_to_each_year(
    results_client: FlaskClient, year: str, days: list[str]
) -> None:
    html = results_client.get(f"/summaries/day/{year}").text
    current = ' aria-current="page"'
    assert read_years(html) == [
        (other, current if other == year else "") for other in ("2026", "2025", "2024")
    ]
    assert re.findall(r'<a href="/days/(.*?)">\1</a>', html) == days


def test_day_values_open_on_the_latest_year(results_client: FlaskClient) -> None:
    html = results_client.get("/summaries/day").text
    assert html == results_client.get("/summaries/day/2026").text


@pytest.mark.parametrize("year", ["2023", "0", "10000"])
def test_day_values_of_a_year_without_any_day(
    results_client: FlaskClient, year: str
) -> None:
    html = results_client.get(f"/summaries/day/{year}").text
    assert f"Aucune journée n'est enregistrée en {year}." in html
    assert [current for _, current in read_years(html)] == ["", "", ""]
    assert "<table" not in html


def test_day_values_refuse_what_is_not_a_year(client: FlaskClient) -> None:
    assert client.get("/summaries/day/hier").status_code == 404


def test_day_values_say_what_is_missing(
    client: FlaskClient, database_path: Path
) -> None:
    for page in ("/summaries/day", "/summaries/day/2026"):
        html = client.get(page).text
        assert '<a href="/measures">Créez-en une</a>' in html
        assert '<a href="/days">Saisissez-en une</a>' in html
        assert '<a href="/import">importez un tableur</a>' in html
        assert "Année affichée" not in html
    with closing(connect(database_path)) as connection:
        _ = connection.execute("INSERT INTO daily_entry VALUES ('2026-03-14')")
        connection.commit()
    html = client.get("/summaries/day").text
    assert "Aucune mesure de type nombre n'existe." in html
    assert "Aucune journée" not in html
    assert "<table" not in html


def read_shades(html: str) -> list[list[tuple[str, str]]]:
    """Rend, ligne par ligne, le texte de chaque résultat et ses classes."""
    body = drop_comments(html.partition("<tbody>")[2])
    rows: list[str] = re.findall(r"<tr.*?>(.*?)</tr>", body, re.DOTALL)
    cells: list[list[tuple[str, str]]] = [
        re.findall(r'<td(?: class="(.*?)")?>(.*?)</td>', row) for row in rows
    ]
    return [[(text, shade) for shade, text in row] for row in cells]


def test_day_values_are_colored_by_the_whole_history(
    results_client: FlaskClient,
) -> None:
    # « pas » vaut 0, 1200 et 1230 : l'échelle est la même chaque année.
    colors = make_color_fields(3, "red", "blue", "green")
    assert submit(results_client, "/color-choices", **colors).status_code == 303
    first, last = (
        "middle-blue extreme-red shade-20",
        "middle-blue extreme-green shade-20",
    )
    white = [("–", "")]
    shown = {
        year: read_shades(results_client.get(f"/summaries/day/{year}").text)
        for year in (2026, 2025, 2024)
    }
    assert shown == {
        # Un zéro est coloré, au contraire d'une valeur absente.
        2026: [[("0", first), *white, ("12,55", ""), *white]],
        2025: [
            [*white * 4],
            [("1230", last), *white, ("-3", ""), ("2", "")],
        ],
        2024: [[("1200", "middle-blue"), *white * 3]],
    }


def test_summaries_share_their_shades(results_client: FlaskClient) -> None:
    # « pas » affiche son minimum et sa progression, « température » n'a pas de couleur.
    colors = make_color_fields(3, "red", "", "green")
    assert submit(results_client, "/color-choices", **colors).status_code == 303
    low, high = "extreme-red shade-20", "extreme-green shade-20"
    shown = {
        view: read_shades(results_client.get(f"/summaries/{view}").text)
        for view in ("week/2026", "week/2025", "month", "year")
    }
    assert {view: [row[:2] for row in rows] for view, rows in shown.items()} == {
        "week/2026": [[("0,0", low), ("-1230,0", low)]],
        # 1200 est la médiane.
        "week/2025": [[("–", ""), ("–", "")], [("1200,0", ""), ("–", "")]],
        # La plus forte hausse, 30, n'existe que par mois et par année.
        "month": [
            [("0,0", low), ("-1230,0", low)],
            [("–", ""), ("–", "")],
            [("1230,0", high), ("+30,0", high)],
            [("1200,0", ""), ("–", "")],
        ],
        "year": [
            [("0,0", low), ("-1230,0", low)],
            [("1230,0", high), ("+30,0", high)],
            [("1200,0", ""), ("–", "")],
        ],
    }
    others = [cell for rows in shown.values() for row in rows for cell in row[2:]]
    assert {shade for _, shade in others} == {""}


VIEWS = ("day/2026", "day/2025", "day/2024", "week/2026", "week/2025", "month", "year")


def read_view_shades(client: FlaskClient) -> list[tuple[str, str]]:
    """Rend chaque case de « pas », dans les quatre vues : valeurs et minimums."""
    pages = [read_shades(client.get(f"/summaries/{view}").text) for view in VIEWS]
    return [row[0] for rows in pages for row in rows]


def read_change_shades(client: FlaskClient) -> list[tuple[str, str]]:
    views = [view for view in VIEWS if not view.startswith("day")]
    pages = [read_shades(client.get(f"/summaries/{view}").text) for view in views]
    return [row[1] for rows in pages for row in rows]


def test_every_view_follows_the_thresholds(results_client: FlaskClient) -> None:
    colors = make_color_fields(3, "red", "", "green")
    assert submit(results_client, "/color-choices", **colors).status_code == 303
    changes = read_change_shades(results_client)
    fixed = make_color_fields(3, "red", "", "green", ("1100", "1160", "1240"))
    assert submit(results_client, "/color-choices", **fixed).status_code == 303
    shades = read_view_shades(results_client)
    # Le même nombre a la même nuance partout, avec ou sans décimale.
    assert {(text.removesuffix(",0"), shade) for text, shade in shades} == {
        ("–", ""),
        ("0", "extreme-red shade-20"),
        ("1200", "extreme-green shade-10"),
        ("1230", "extreme-green shade-18"),
    }
    # Une progression garde son échelle automatique.
    assert read_change_shades(results_client) == changes
    # Une valeur exceptionnelle ne change plus la nuance des autres.
    fields = {"measure-3": "900000"}
    assert submit_day(results_client, "2026-03-13", **fields).status_code == 303
    after = read_view_shades(results_client)
    assert ("900000", "extreme-green shade-20") in after
    assert set(shades) <= set(after)


def test_day_shades_follow_corrections(results_client: FlaskClient) -> None:
    colors = make_color_fields(3, "", "", "green")
    assert submit(results_client, "/color-choices", **colors).status_code == 303
    page = "/summaries/day/2025"
    before = ("1230", "extreme-green shade-20")
    assert read_shades(results_client.get(page).text)[1][0] == before
    # 1230 était la plus grande valeur, et devient la médiane.
    fields = {"measure-3": "1300"}
    assert submit_day(results_client, "2026-03-14", **fields).status_code == 303
    assert read_shades(results_client.get(page).text)[1][0] == ("1230", "")


def test_day_values_need_a_day(filled_client: FlaskClient) -> None:
    html = filled_client.get("/summaries/day").text
    assert "Aucune mesure" not in html
    assert "Aucune journée n'est enregistrée." in html
    assert "<table" not in html


def read_points(html: str) -> list[tuple[float, float]]:
    """Rend la position de chaque point du graphique."""
    points: list[tuple[str, str]] = re.findall(r'<circle cx="(.*?)" cy="(.*?)"', html)
    return [(float(x), float(y)) for x, y in points]


def read_labels(html: str, kind: str) -> list[str]:
    labels: list[str] = re.findall(rf'<text [^>]*class="{kind}">(.*?)</text>', html)
    return labels


def test_evolution_lists_every_number_measure_by_group(
    summary_client: FlaskClient,
) -> None:
    # « sport » précède « météo », et la « pluie » de « météo » n'est plus suivie.
    assert read_select(summary_client.get("/evolution").text, "measure") == [
        *("*sport – &lt;b&gt;pas&lt;/b&gt;", "sport – pluie"),
        *("météo – température", "météo – pluie"),
    ]


def read_dates(html: str) -> list[str]:
    dates: list[str] = re.findall(r'<input type="date" [^>]*value="(.*?)"', html)
    return dates


def test_evolution_opens_on_the_first_measure_by_month_over_a_year(
    results_client: FlaskClient,
) -> None:
    html = results_client.get("/evolution").text
    # Les valeurs de 2024 et de janvier 2025 sont hors de l'année affichée. Seul le
    # mois en cours, incomplet, a une valeur.
    assert read_points(html) == []
    assert html.count("<path ") == 1
    assert read_select(html, "span") == ["jour", "semaine", "*mois", "année"]
    assert "minimum par mois, du samedi 15 mars 2025 au dimanche 15 mars 2026" in html
    assert read_dates(html) == ["2025-03-15", "2026-03-15"]
    assert read_labels(html, "value-label") == ["0"]


def test_evolution_shows_the_chosen_measure_with_its_unit(
    results_client: FlaskClient,
) -> None:
    html = results_client.get("/evolution?measure=1&span=day").text
    assert "*météo – température" in read_options(html)
    assert "météo – température (°C) par jour, du" in html
    assert read_labels(html, "unit") == ["°C"]
    assert read_labels(html, "value-label") == ["12,55"]


def test_evolution_has_no_unit_label_without_a_unit(
    results_client: FlaskClient,
) -> None:
    assert read_labels(results_client.get("/evolution").text, "unit") == []


def test_evolution_has_a_point_per_value_and_breaks_on_a_missing_one(
    day_client: FlaskClient, database_path: Path
) -> None:
    with closing(connect(database_path)) as connection:
        _ = connection.executescript(
            """
            INSERT INTO daily_entry (day)
            VALUES
                ('2025-03-14'), ('2025-03-15'), ('2025-03-16'), ('2025-03-17'),
                ('2025-03-18');
            INSERT INTO daily_comment (day, category, comment, position)
            VALUES ('2025-03-16', 'negative', 'repos', 1);
            INSERT INTO daily_value (measure_id, value_type, day, number_value)
            VALUES
                (9, 'number', '2025-03-14', 99), (9, 'number', '2025-03-15', 1),
                (9, 'number', '2025-03-17', 4), (9, 'number', '2025-03-18', 2);
            """
        )
    html = day_client.get("/evolution?measure=9&span=day").text
    # La veille de la période affichée n'a pas de point.
    (first_x, bottom), (second_x, top), (third_x, _) = read_points(html)
    assert first_x < second_x < third_x
    assert bottom > top
    lines: list[str] = re.findall(r'<polyline points="(.*?)"', html)
    assert [line.split()[0] for line in lines] == [f"{second_x},{top}"]
    assert read_labels(html, "value-label")[0] == "1"


def test_evolution_says_when_the_measure_has_no_result(
    results_client: FlaskClient,
) -> None:
    html = results_client.get("/evolution?measure=9").text
    assert (
        "Cette mesure n'a aucun résultat du samedi 15 mars 2025 au dimanche 15 mars"
        in html
    )
    assert "<svg" not in html
    assert "*météo – pluie" in read_options(html)


def test_evolution_invites_to_create_a_number_measure(client: FlaskClient) -> None:
    for page in ("/evolution", "/evolution?measure=1"):
        html = client.get(page).text
        assert "Aucune mesure de type nombre n'existe." in html
        assert '<a href="/measures">Créez-en une</a>' in html
        assert "<select" not in html


@pytest.mark.parametrize(
    "choice",
    [
        # La mesure 2 est un texte.
        *("measure=2", "measure=99", "measure=", "measure=température", "measure=01"),
        *("span=decade", "summary=median", "summary=", "shortcut=decade"),
    ],
)
def test_evolution_refuses_an_unknown_choice(
    filled_client: FlaskClient, choice: str
) -> None:
    assert filled_client.get(f"/evolution?{choice}").status_code == 404


@pytest.fixture
def weighted_client(results_client: FlaskClient, database_path: Path) -> FlaskClient:
    """Donne deux valeurs à « température » en mars 2026, de poids 3 et 1."""
    with closing(connect(database_path)) as connection:
        _ = connection.executescript(
            """
            INSERT INTO daily_entry (day) VALUES ('2026-03-13');
            INSERT INTO daily_value (measure_id, value_type, day, number_value)
            VALUES
                (1, 'number', '2026-03-13', 10), (9, 'number', '2026-03-13', 3),
                (9, 'number', '2026-03-14', 1);
            """
        )
    return results_client


def read_select(html: str, name: str) -> list[str]:
    return read_options(
        html.partition(f'<select id="{name}"')[2].partition("</select>")[0]
    )


@pytest.mark.parametrize("span", ["week", "month"])
@pytest.mark.parametrize(
    ("summary_type", "expected"),
    [
        ("mean", "11,275"),
        # Ni le minimum ni la progression ne sont choisis pour cette mesure.
        ("min", "10"),
        ("max", "12,55"),
        ("change", "15,55"),
        ("weighted_mean", "10,6375"),
    ],
)
def test_evolution_shows_each_summary_of_a_period(
    weighted_client: FlaskClient, span: str, summary_type: str, expected: str
) -> None:
    url = f"/evolution?measure=1&span={span}&summary={summary_type}"
    html = weighted_client.get(url).text
    # Une seule période a une valeur, donc une seule graduation, sans arrondi.
    assert read_labels(html, "value-label") == [expected]


def test_evolution_keeps_the_whole_summary_of_a_period_partly_shown(
    results_client: FlaskClient,
) -> None:
    html = results_client.get("/evolution?measure=3&span=year&summary=max").text
    # Le maximum de 2025, 1 230, date de janvier, avant le début de l'année affichée.
    # Celui de 2026 est zéro.
    assert read_labels(html, "value-label") == ["0", "500", "1000"]
    assert "(°C)" not in html
    assert "sport – &lt;b&gt;pas&lt;/b&gt;, maximum par année, du" in html


def test_evolution_gives_an_incomplete_period_another_shape(
    results_client: FlaskClient,
) -> None:
    html = results_client.get("/evolution?measure=3&span=year&summary=max").text
    assert len(read_points(html)) == 1
    assert html.count("<path ") == 1
    assert "Un losange marque une période incomplète." in html
    html = results_client.get("/evolution?measure=3&span=day").text
    assert "<path " not in html
    assert "losange" not in html


def test_evolution_offers_the_weighted_mean_only_with_a_weight(
    results_client: FlaskClient,
) -> None:
    html = results_client.get("/evolution?measure=1&span=week").text
    assert read_select(html, "span") == ["jour", "*semaine", "mois", "année"]
    assert read_select(html, "summary") == [
        *("*moyenne", "minimum", "maximum", "progression", "moyenne pondérée"),
    ]
    html = results_client.get("/evolution?measure=3&span=week").text
    # Le minimum est le premier résumé choisi pour cette mesure.
    assert read_select(html, "summary") == [
        *("moyenne", "*minimum", "maximum", "progression"),
    ]


def test_evolution_replaces_a_summary_that_the_measure_lacks(
    results_client: FlaskClient,
) -> None:
    url = "/evolution?measure=3&span=month&summary=weighted_mean"
    assert "*minimum" in read_select(results_client.get(url).text, "summary")


def test_evolution_by_day_only_keeps_a_summary_already_asked(
    results_client: FlaskClient,
) -> None:
    html = results_client.get("/evolution?span=day").text
    assert 'name="summary"' not in html
    html = results_client.get("/evolution?span=day&summary=max").text
    assert '<input type="hidden" name="summary" value="max">' in html


@pytest.mark.parametrize(
    ("shortcut", "start", "point_count"),
    [("quarter", "2025-12-15", 1), ("year", "2025-03-15", 1), ("all", "2024-12-30", 3)],
)
def test_evolution_shortcuts_end_today_and_keep_the_other_choices(
    results_client: FlaskClient, shortcut: str, start: str, point_count: int
) -> None:
    # Le formulaire envoie aussi les dates affichées, même invalides.
    url = "/evolution?measure=3&span=day&summary=max&start=&end=2025-01-05"
    html = results_client.get(f"{url}&shortcut={shortcut}").text
    assert read_dates(html) == [start, "2026-03-15"]
    assert len(read_points(html)) == point_count
    assert "*sport – &lt;b&gt;pas&lt;/b&gt;" in read_select(html, "measure")
    assert "*jour" in read_select(html, "span")
    assert 'name="summary" value="max"' in html


@pytest.mark.parametrize(
    ("start", "end", "point_count"),
    [
        # Les deux bornes sont comprises.
        ("2024-12-30", "2025-01-05", 2),
        ("2024-12-31", "2025-01-05", 1),
        ("2024-12-30", "2025-01-04", 1),
        ("2025-01-05", "2025-01-05", 1),
        # Des dates très éloignées ne calculent pas des siècles de jours vides.
        ("0001-01-01", "9999-12-31", 3),
    ],
)
def test_evolution_shows_only_the_chosen_dates(
    results_client: FlaskClient, start: str, end: str, point_count: int
) -> None:
    url = f"/evolution?measure=3&span=day&start={start}&end={end}"
    html = results_client.get(url).text
    assert len(read_points(html)) == point_count
    assert read_dates(html) == [start, end]


@pytest.mark.parametrize("span", ["week", "month", "year"])
def test_evolution_shows_only_the_periods_of_the_chosen_dates(
    results_client: FlaskClient, span: str
) -> None:
    url = f"/evolution?measure=3&span={span}&summary=max"
    # Toutes les périodes, sans déborder du calendrier.
    html = results_client.get(f"{url}&start=0001-01-01&end=9999-12-31").text
    assert html.count("<path ") == 1
    # Le 30 décembre 2024 et le 5 janvier 2025 sont dans la même semaine.
    assert len(read_points(html)) == (1 if span == "week" else 2)
    html = results_client.get(f"{url}&start=2025-01-02&end=2025-01-03").text
    assert read_labels(html, "value-label") == ["1230"]


@pytest.mark.parametrize(
    ("start", "end", "field", "message"),
    [
        (
            "2026-02-30",
            "2026-03-01",
            "start",
            "La date « 2026-02-30 » n&#39;existe pas.",
        ),
        ("2026-02-01", "hier", "end", "La date « hier » n&#39;existe pas."),
        ("", "2026-03-01", "start", "La date de début est vide."),
        (
            "2026-03-02",
            "2026-03-01",
            "start",
            "La date de début est après la date de fin.",
        ),
    ],
)
def test_evolution_explains_refused_dates_and_keeps_the_choices(
    results_client: FlaskClient, start: str, end: str, field: str, message: str
) -> None:
    url = f"/evolution?measure=1&span=week&summary=max&start={start}&end={end}"
    response = results_client.get(url)
    html = response.text
    assert response.status_code == 422
    assert f'<p id="{field}-error" role="alert">{message}</p>' in html
    assert html.count('role="alert"') == 1
    assert f'aria-describedby="{field}-error"' in html
    assert read_dates(html) == [start, end]
    assert "*météo – température" in read_select(html, "measure")
    assert "*semaine" in read_select(html, "span")
    assert "*maximum" in read_select(html, "summary")
    assert "<svg" not in html
    assert "aucun résultat" not in html


@pytest.mark.parametrize(
    ("start", "end"), [("2020-01-01", "2020-12-31"), ("2026-04-01", "2026-05-01")]
)
def test_evolution_has_no_result_outside_recorded_days(
    results_client: FlaskClient, start: str, end: str
) -> None:
    for span in ("day", "week", "month"):
        url = f"/evolution?measure=3&span={span}&start={start}&end={end}"
        response = results_client.get(url)
        assert response.status_code == 200
        assert "Cette mesure n'a aucun résultat du" in response.text


def test_evolution_has_no_result_without_any_day(filled_client: FlaskClient) -> None:
    for url in ("/evolution", "/evolution?shortcut=all"):
        assert "Cette mesure n'a aucun résultat du" in filled_client.get(url).text


def read_point_labels(html: str) -> list[str]:
    labels: list[str] = re.findall(r'data-label="(.*?)"', html)
    return labels


@pytest.mark.parametrize(
    ("choices", "expected"),
    [
        # Une valeur quotidienne est affichée telle que saisie.
        (
            "measure=1&span=day",
            ["dimanche 5 janvier 2025 : -3 °C", "samedi 14 mars 2026 : 12,55 °C"],
        ),
        # Un résumé l'est comme dans le tableau des résumés, avec ses décimales.
        (
            "measure=1&span=week&summary=max",
            [
                "2025-S01, du 30 décembre 2024 au 5 janvier 2025 : -3 °C",
                "2026-S11, du 9 au 15 mars 2026 : 13 °C (incomplète)",
            ],
        ),
        (
            "measure=3&span=month&summary=change",
            ["2025-01 : +30,0", "2026-03 : -1230,0 (incomplète)"],
        ),
        (
            "measure=3&span=year&summary=min",
            ["2024 : 1200,0", "2025 : 1230,0", "2026 : 0,0 (incomplète)"],
        ),
    ],
)
def test_evolution_names_each_point_with_its_exact_value(
    results_client: FlaskClient, choices: str, expected: list[str]
) -> None:
    html = results_client.get(f"/evolution?shortcut=all&{choices}").text
    assert read_point_labels(html) == expected
    # La page s'ouvre sur le dernier point, annoncé aussi à un lecteur d'écran.
    assert f'<p id="reading">{expected[-1]}</p>' in html
    assert f'aria-valuetext="{expected[-1]}"' in html
    count = len(expected)
    assert f'aria-valuemax="{count}" aria-valuenow="{count}"' in html


def test_evolution_chart_is_read_with_the_keyboard(
    results_client: FlaskClient,
) -> None:
    html = results_client.get("/evolution").text
    assert 'tabindex="0" role="slider" aria-labelledby="chart-title"' in html
    assert '<script src="/static/evolution.js"></script>' in html
    assert results_client.get("/static/evolution.js").status_code == 200


def test_evolution_script_needs_a_chart(filled_client: FlaskClient) -> None:
    for page in ("/evolution", "/evolution?start="):
        assert "evolution.js" not in filled_client.get(page).text


def read_settings_fields(html: str) -> Iterator[tuple[str, str]]:
    """Rend ce que le navigateur enverrait si rien n'était changé dans la page."""
    fields: list[tuple[str, str, str]] = re.findall(
        r'<(input|select) [^>]*name="([a-z_]+-\d+)"(.*?)(?=<input|<select|</form>)',
        html,
        re.DOTALL,
    )
    for tag, name, rest in fields:
        pattern = r'value="(\d+)" selected' if tag == "select" else '^ value="(.*?)"'
        value = re.search(pattern, rest)
        if value is not None:
            yield name, unescape(value[1])
        elif rest.partition(">")[0].endswith(" checked"):
            yield name, "on"


def read_settings_page(client: FlaskClient) -> dict[str, str]:
    return dict(read_settings_fields(client.get("/measure-settings").text))


def read_measure_table(database_path: Path) -> list[tuple[object, ...]]:
    with closing(connect(database_path)) as connection:
        rows = connection.execute("SELECT * FROM measure ORDER BY id").fetchall()
        return [tuple(row) for row in cast(list[sqlite3.Row], rows)]


def test_settings_show_every_group_and_measure(summary_client: FlaskClient) -> None:
    html = summary_client.get("/measure-settings").text
    assert dict(read_settings_fields(html)) == {
        "group_name-2": "sport",
        **{"name-3": "<b>pas</b>", "group_id-3": "2", "is_tracked-3": "on"},
        **{"unit-3": "", "decimals-3": "1"},
        **{"name-10": "pluie", "group_id-10": "2", "is_tracked-10": "on"},
        **{"unit-10": "", "decimals-10": "0"},
        "group_name-1": "météo",
        **{"name-1": "température", "group_id-1": "1", "is_tracked-1": "on"},
        **{"unit-1": "°C", "decimals-1": "0"},
        # Un texte n'a ni unité ni décimales.
        **{"name-2": "ciel", "group_id-2": "1", "is_tracked-2": "on"},
        # Cette « pluie » n'est plus suivie.
        **{"name-9": "pluie", "group_id-9": "1", "unit-9": "", "decimals-9": "1"},
        # Un groupe sans mesure peut aussi changer de nom.
        "group_name-3": "jeux",
    }
    assert re.findall(r"<td>(nombre|texte)</td>", html) == [
        *("nombre", "nombre", "nombre", "texte", "nombre")
    ]
    assert html.count("Aucune mesure dans ce groupe.") == 1
    labels: list[str] = re.findall(r'aria-label="(.*?)"', html.partition("<form")[2])
    assert labels[0] == "sport : nom du groupe"
    settings = ("nom", "groupe", "unité", "décimales", "suivie", "monter", "descendre")
    assert labels[1:3] == ["sport : monter", "sport : descendre"]
    assert labels[10:17] == [f"sport – pluie : {setting}" for setting in settings]
    assert len(set(labels)) == len(labels)


def test_every_group_and_measure_can_be_moved(summary_client: FlaskClient) -> None:
    html = summary_client.get("/measure-settings").text
    # Le nom que le script annonce, sur un groupe entier ou sur une seule ligne.
    assert re.findall(r'<(tbody|tr) data-movable="(.*?)">', html) == [
        *[("tbody", "sport"), ("tr", "sport – &lt;b&gt;pas&lt;/b&gt;")],
        *[("tr", "sport – pluie"), ("tbody", "météo"), ("tr", "météo – température")],
        *[("tr", "météo – ciel"), ("tr", "météo – pluie"), ("tbody", "jeux")],
    ]
    # Sans « type », un bouton enverrait le formulaire.
    buttons = re.findall(r'<button type="button" data-offset="(-?1)" .*?>(.)<', html)
    assert buttons == [("-1", "↑"), ("1", "↓")] * 8
    assert html.count('id="move-announcement"') == 1
    # Le script cherche le tableau à son chargement.
    assert html.index("</form>") < html.index("/static/measure_order.js")
    assert summary_client.get("/static/measure_order.js").status_code == 200


def test_submit_settings_saves_the_whole_table(
    results_client: FlaskClient, database_path: Path
) -> None:
    page = "/measure-settings"
    before = read_measure_table(database_path)
    fields = read_settings_page(results_client)
    # Renvoyer la page telle qu'elle est affichée ne change rien.
    assert submit(results_client, page, **fields).status_code == 303
    assert read_measure_table(database_path) == before
    choices = read_choices(database_path)
    fields |= {
        **{"group_name-1": " climat ", "group_name-2": "météo"},
        **{"name-1": " chaleur ", "unit-1": "K", "decimals-1": "2"},
        "group_id-10": "3",
    }
    response = submit(results_client, page, **fields)
    assert (response.status_code, response.location) == (303, f"{page}?saved=1")
    html = results_client.get(f"{page}?saved=1").text
    assert "Modifications enregistrées." in html
    saved = {"group_name-1": "climat", "name-1": "chaleur"}
    assert dict(read_settings_fields(html)) == fields | saved
    assert read_choices(database_path) == choices
    # Les autres pages suivent.
    day = results_client.get("/days/2025-01-05").text
    assert ("chaleur (K)", "-3") in read_fields(day)
    assert re.findall(r"<legend>(.*?)</legend>", day) == [
        *("météo", "climat", "jeux", "Commentaires")
    ]
    week = results_client.get("/summaries/week/2025").text
    assert "<span>chaleur (K)</span>" in week
    assert "-3,00" in read_rows(week)[-1]
    evolution = results_client.get("/evolution?measure=1&span=day").text
    assert "climat – chaleur (K) par jour, du" in evolution


def test_fewer_decimals_keep_the_values(results_client: FlaskClient) -> None:
    fields = read_settings_page(results_client)

    def show_with(decimals: str) -> str:
        changes = {"decimals-1": decimals}
        response = submit(results_client, "/measure-settings", **fields | changes)
        assert response.status_code == 303
        # Moyenne de « température » en mars 2026, après les deux résumés de « pas ».
        return read_rows(results_client.get("/summaries/month").text)[0][3]

    assert [show_with(decimals) for decimals in ("2", "0", "2")] == [
        *("12,55", "13", "12,55")
    ]


def test_submit_settings_explains_refusal_and_keeps_input(
    summary_client: FlaskClient, database_path: Path
) -> None:
    before = read_measure_table(database_path)
    fields = read_settings_page(summary_client) | {
        **{"group_name-3": "sport", "name-10": "ciel", "group_id-10": "1"},
        **{"unit-1": "beaucoup trop", "decimals-3": "1,5"},
    }
    del fields["is_tracked-3"]
    for name in ("name-9", "group_id-9", "unit-9", "decimals-9"):
        del fields[name]
    response = submit(summary_client, "/measure-settings", **fields)
    assert response.status_code == 422
    assert "Rien n'a été enregistré" in response.text
    assert "Modifications enregistrées." not in response.text
    assert " data-unsaved>" in response.text
    errors: list[tuple[str, str]] = re.findall(
        r'<p id="(.*?)-error" role="alert">(.*?)</p>', response.text
    )
    pas = "« sport – &lt;b&gt;pas&lt;/b&gt; »"
    assert dict(errors) == {
        "decimals-3": f"{pas} : le nombre de décimales doit être un entier de 0 à 10.",
        "name-10": "« sport – pluie » : le nom « ciel » est déjà pris dans le groupe "
        + "« météo ».",
        "unit-1": "« météo – température » : l&#39;unité dépasse 10 caractères.",
        "group_name-3": "« jeux » : le nom « sport » est déjà pris par un "
        + "autre groupe.",
    }
    described: list[str] = re.findall(
        r'aria-invalid="true" aria-describedby="(.*?)-error"', response.text
    )
    assert described == list(dict(errors))
    # La mesure 9, absente de l'envoi, montre ses réglages enregistrés.
    shown = dict(read_settings_fields(response.text))
    rain = {"name-9": "pluie", "group_id-9": "1", "unit-9": "", "decimals-9": "1"}
    assert shown == fields | rain
    assert read_measure_table(database_path) == before


def list_shown_rows(html: str) -> list[str]:
    """Rend les groupes et les mesures du tableau, dans l'ordre affiché."""
    names = [name for name, _ in read_settings_fields(html)]
    return [name for name in names if name.startswith(("group_name-", "name-"))]


def move_rows(fields: dict[str, str], *names: str) -> dict[str, str]:
    """Place d'abord les champs de ces lignes, dans l'ordre donné, puis les autres."""
    return {name: fields[name] for name in names} | fields


def test_refused_settings_keep_the_chosen_order(
    summary_client: FlaskClient, database_path: Path
) -> None:
    before = read_measure_table(database_path)
    order = ["group_name-1", "name-9", "name-1", "name-2"]
    order += ["group_name-2", "name-10", "name-3"]
    fields = move_rows(read_settings_page(summary_client), *order)
    # Comme si ce groupe avait été créé depuis l'ouverture de la page.
    del fields["group_name-3"]
    fields |= {"name-9": "averse", "unit-1": "beaucoup trop"}
    response = submit(summary_client, "/measure-settings", **fields)
    assert response.status_code == 422
    assert list_shown_rows(response.text) == [*order, "group_name-3"]
    shown = dict(read_settings_fields(response.text))
    assert shown == fields | {"group_name-3": "jeux"}
    # Rien n'est enregistré : la page rouverte montre l'ordre de départ.
    assert read_measure_table(database_path) == before
    assert list_shown_rows(summary_client.get("/measure-settings").text) == [
        *("group_name-2", "name-3", "name-10"),
        *("group_name-1", "name-1", "name-2", "name-9", "group_name-3"),
    ]


def read_values(database_path: Path) -> list[tuple[object, ...]]:
    query = "SELECT * FROM daily_value ORDER BY measure_id, day"
    with closing(connect(database_path)) as connection:
        rows = cast(list[sqlite3.Row], connection.execute(query).fetchall())
        return [tuple(row) for row in rows]


def test_submit_settings_saves_the_order_for_every_page(
    results_client: FlaskClient, database_path: Path
) -> None:
    values, choices = read_values(database_path), read_choices(database_path)
    order = ["group_name-3", "group_name-1", "name-9", "name-2", "name-1"]
    order += ["group_name-2", "name-10", "name-3"]
    fields = move_rows(read_settings_page(results_client), *order)
    # Une valeur tapée est enregistrée avec l'ordre.
    fields |= {"name-3": "marche"}
    response = submit(results_client, "/measure-settings", **fields)
    assert response.status_code == 303

    def read_page(url: str) -> str:
        return results_client.get(url).text

    settings_page = read_page("/measure-settings")
    assert list_shown_rows(settings_page) == order
    assert dict(read_settings_fields(settings_page)) == fields
    assert (read_values(database_path), read_choices(database_path)) == (
        *(values, choices),
    )
    assert read_cells(read_page("/measures")) == [
        *("jeux", "météo", "pluie", "nombre", "", "1", "ciel", "texte", "", ""),
        *("température", "nombre", "°C", "0"),
        *("sport", "pluie", "nombre", "", "0", "marche", "nombre", "", "1"),
    ]
    # « pluie », du groupe « météo », n'est plus suivie.
    day = read_page("/days/2025-01-05")
    assert re.findall(r"<legend>(.*?)</legend>", day) == [
        *("météo", "sport", "Commentaires")
    ]
    assert [label for label, _ in read_fields(day)] == [
        *("ciel", "température (°C)", "pluie", "marche")
    ]
    for page in ("/summary-choices", "/color-choices"):
        assert re.findall(r'<th scope="row.*?>(.*?)</th>', read_page(page)) == [
            *("météo", "pluie", "température", "sport", "pluie", "marche")
        ]
    head = read_page("/summaries/day").partition("<tbody>")[0]
    assert re.findall(r'<th scope="col">(.*?)</th>', head) == [
        *("pluie", "température (°C)", "pluie", "marche")
    ]
    head = read_page("/summaries/week").partition("<tbody>")[0]
    assert re.findall(r"<span>(.*?)</span>", head) == [
        *("météo", "sport", "pluie", "température (°C)", "marche")
    ]
    assert read_select(read_page("/evolution"), "measure") == [
        *("*météo – pluie", "météo – température", "sport – pluie", "sport – marche")
    ]


def test_new_group_and_measure_come_after_the_saved_order(
    summary_client: FlaskClient,
) -> None:
    order = ["group_name-3", "group_name-2", "name-10", "name-3"]
    order += ["group_name-1", "name-2", "name-9", "name-1"]
    fields = move_rows(read_settings_page(summary_client), *order)
    # Tous deux sont créés pendant que la page est ouverte.
    new = {"group_id": "2", "name": "vélo", "value_type": "number", "decimals": "1"}
    assert submit(summary_client, "/measures", **new).status_code == 303
    assert submit(summary_client, "/measure-groups", name="maison").status_code == 303
    assert submit(summary_client, "/measure-settings", **fields).status_code == 303
    assert list_shown_rows(summary_client.get("/measure-settings").text) == [
        *(*order[:4], "name-11", *order[4:], "group_name-4")
    ]


def test_measure_moved_up_then_to_another_group_is_its_last(
    summary_client: FlaskClient,
) -> None:
    fields = move_rows(
        read_settings_page(summary_client), "group_name-2", "name-10", "name-3"
    )
    fields |= {"group_id-10": "1", "name-10": "averse"}
    assert submit(summary_client, "/measure-settings", **fields).status_code == 303
    assert list_shown_rows(summary_client.get("/measure-settings").text) == [
        *("group_name-2", "name-3"),
        *("group_name-1", "name-1", "name-2", "name-9", "name-10", "group_name-3"),
    ]


def test_submit_settings_leaves_a_new_measure_alone(
    summary_client: FlaskClient, database_path: Path
) -> None:
    fields = read_settings_page(summary_client)
    new = {"group_id": "3", "name": "échecs", "value_type": "number", "decimals": "4"}
    assert submit(summary_client, "/measures", **new).status_code == 303
    assert submit(summary_client, "/measure-groups", name="maison").status_code == 303
    before = read_measure_table(database_path)
    assert submit(summary_client, "/measure-settings", **fields).status_code == 303
    assert read_measure_table(database_path) == before
    assert read_settings_page(summary_client)["group_name-4"] == "maison"


def test_submit_settings_refuses_incomplete_and_foreign_requests(
    summary_client: FlaskClient, database_path: Path
) -> None:
    before = read_measure_table(database_path)
    response = submit(summary_client, "/measure-settings", **{"name-1": "chaleur"})
    assert response.status_code == 400
    response = summary_client.post(
        "/measure-settings",
        data=read_settings_page(summary_client) | {"name-1": "chaleur"},
        headers={"Origin": "https://example.com"},
    )
    assert response.status_code == 403
    assert read_measure_table(database_path) == before


def test_untracked_measure_only_leaves_the_day_page(
    weighted_client: FlaskClient, database_path: Path
) -> None:
    client, day = weighted_client, "/days/2026-03-14"
    other_pages = [
        *("/summaries/day", "/summaries/week", "/summaries/month", "/summaries/year"),
        *("/evolution?measure=1&span=month&summary=weighted_mean", "/measures"),
        *("/summary-choices", "/color-choices"),
    ]

    def show_other_pages() -> list[str]:
        return [client.get(page).text for page in other_pages]

    fields_before = read_fields(client.get(day).text)
    pages_before = show_other_pages()
    settings = read_settings_page(client)
    untracked = settings.copy()
    del untracked["is_tracked-1"]
    assert submit(client, "/measure-settings", **untracked).status_code == 303
    temperature = ("température (°C)", "12,55")
    fields = read_fields(client.get(day).text)
    assert fields == [field for field in fields_before if field != temperature]
    assert show_other_pages() == pages_before
    # Enregistrer la journée ne touche pas à la valeur de « température ».
    assert submit_day(client, "2026-03-14", **{"measure-3": "8"}).status_code == 303
    assert read_entry(database_path, date(2026, 3, 14))["values"][1] == 12.55
    # De nouveau suivie, elle revient à sa place, avec sa valeur.
    assert submit(client, "/measure-settings", **settings).status_code == 303
    assert read_fields(client.get(day).text) == [
        ("&lt;b&gt;pas&lt;/b&gt;", "8"),
        *fields_before[1:],
    ]


def test_untracked_weight_still_counts(weighted_client: FlaskClient) -> None:
    url = "/evolution?measure=1&span=month&summary=weighted_mean"
    settings = read_settings_page(weighted_client)
    # « température » a pour poids la mesure 9, suivie puis non suivie.
    for fields in (settings | {"is_tracked-9": "on"}, settings):
        response = submit(weighted_client, "/measure-settings", **fields)
        assert response.status_code == 303
        html = weighted_client.get(url).text
        assert read_labels(html, "value-label") == ["10,6375"]


def test_day_without_any_tracked_measure_leads_to_the_measures(
    day_client: FlaskClient,
) -> None:
    settings = {
        name: value
        for name, value in read_settings_page(day_client).items()
        if not name.startswith("is_tracked")
    }
    assert submit(day_client, "/measure-settings", **settings).status_code == 303
    response = day_client.get("/days/2026-03-14")
    assert response.status_code == 200
    assert "Aucune mesure n'est suivie." in response.text
    assert '<a href="/measures">Créez-en une</a>' in response.text
    assert read_fields(response.text) == []


def read_main(html: str) -> str:
    """Rend le texte de la page, sans le menu ni les balises."""
    text = re.sub(r"<.*?>", "", html.partition("<main>")[2])
    return unescape(" ".join(text.split()))


def test_each_measure_leads_to_its_deletion(summary_client: FlaskClient) -> None:
    html = summary_client.get("/measures").text
    links = re.findall(r'<a href="(/measures/.*?)" aria-label="(.*?)">(.*?)</a>', html)
    assert links == [
        (f"/measures/{id}/deletion", f"{label} : supprimer", "Supprimer")
        for id, label in (
            (3, "sport – &lt;b&gt;pas&lt;/b&gt;"),
            (10, "sport – pluie"),
            (1, "météo – température"),
            (2, "météo – ciel"),
            (9, "météo – pluie"),
        )
    ]


def test_deletion_page_says_what_will_be_erased(
    results_client: FlaskClient, database_path: Path
) -> None:
    before = read_measure_table(database_path), read_values(database_path)
    response = results_client.get("/measures/3/deletion")
    assert response.status_code == 200
    assert "<strong>sport – &lt;b&gt;pas&lt;/b&gt;</strong>" in response.text
    text = read_main(response.text)
    assert (
        "Ses 3 valeurs, du lundi 30 décembre 2024 au samedi 14 mars 2026, seront "
        "effacées. C'est définitif."
    ) in text
    assert "le prochain import la créera de nouveau" in text
    assert "décochez plutôt « Suivie » dans « Modifier les mesures »" in text
    assert '<a href="/measures">Revenir aux mesures</a>' in response.text
    # Ouvrir la page n'efface rien.
    after = read_measure_table(database_path), read_values(database_path)
    assert after == before


def test_deletion_page_of_a_measure_without_values(
    summary_client: FlaskClient,
) -> None:
    text = read_main(summary_client.get("/measures/10/deletion").text)
    assert "Elle n'a aucune valeur. C'est définitif." in text
    assert "Pour garder ses valeurs" not in text


def test_deletion_page_refuses_a_weight(summary_client: FlaskClient) -> None:
    # « pluie », du groupe « météo », sert de poids à « température ».
    response = summary_client.get("/measures/9/deletion")
    assert response.status_code == 200
    text = read_main(response.text)
    assert "« météo – pluie » ne peut pas être supprimée" in text
    assert re.findall(r"<li>(.*?)</li>", response.text) == ["météo – température"]
    assert '<a href="/summary-choices">Choix des résumés</a>' in response.text
    assert "définitif" not in text


def test_deletion_page_says_that_the_measure_is_gone(
    summary_client: FlaskClient,
) -> None:
    response = summary_client.get("/measures/99/deletion")
    assert response.status_code == 404
    assert "Cette mesure n'existe pas, ou elle est déjà supprimée." in read_main(
        response.text
    )
    assert "définitif" not in response.text


def read_deletion_fields(client: FlaskClient, measure_id: int) -> dict[str, str]:
    """Rend ce que le bouton de la page de confirmation enverrait."""
    html = client.get(f"/measures/{measure_id}/deletion").text
    fields: list[tuple[str, str]] = re.findall(
        r'<input type="hidden" name="(.*?)" value="(.*?)">', html, re.DOTALL
    )
    return {name: unescape(value) for name, value in fields}


def test_submit_deletion_erases_the_measure_everywhere(
    results_client: FlaskClient, database_path: Path
) -> None:
    others = [row for row in read_measure_table(database_path) if row[0] != 3]
    values = [row for row in read_values(database_path) if row[0] != 3]
    page = "/measures/3/deletion"
    assert (
        "<button>Supprimer la mesure et ses 3 valeurs</button>"
        in results_client.get(page).text
    )
    response = submit(results_client, page, **read_deletion_fields(results_client, 3))
    assert response.status_code == 303
    html = results_client.get(response.location).text
    assert (
        '<p role="status">Mesure supprimée : sport – &lt;b&gt;pas&lt;/b&gt;</p>' in html
    )
    assert read_measure_table(database_path) == others
    assert read_values(database_path) == values
    pages = [
        *("/measures", "/measure-settings", "/summary-choices", "/color-choices"),
        *("/summaries/week", "/summaries/month", "/summaries/year", "/summaries/day"),
        *("/evolution", "/days/2026-03-14"),
    ]
    for url in pages:
        response = results_client.get(url)
        assert response.status_code == 200
        assert "pas&lt;/b&gt;" not in response.text
    # Le 30 décembre 2024 n'avait que cette mesure.
    with closing(connect(database_path)) as connection:
        assert date(2024, 12, 30) not in list_days(connection)


def test_submit_deletion_asks_again_when_something_changed(
    results_client: FlaskClient, database_path: Path
) -> None:
    page, fields = "/measures/3/deletion", read_deletion_fields(results_client, 3)
    assert fields == {"label": "sport – <b>pas</b>", "value_count": "3"}
    response = submit_day(results_client, "2026-03-13", **{"measure-3": "5"})
    assert response.status_code == 303
    before = read_measure_table(database_path), read_values(database_path)
    refused = [
        fields,
        # La même adresse montrait une autre mesure.
        fields | {"label": "sport – vélo", "value_count": "4"},
        *({"label": fields["label"]}, fields | {"value_count": "tout"}),
    ]
    for sent in refused:
        response = submit(results_client, page, **sent)
        assert response.status_code == 409
        text = read_main(response.text)
        assert "Rien n'a été supprimé" in text
        assert "Ses 4 valeurs, du" in text
    after = read_measure_table(database_path), read_values(database_path)
    assert after == before
    # Avec le nouveau nombre, la suppression est acceptée.
    fields = read_deletion_fields(results_client, 3)
    assert submit(results_client, page, **fields).status_code == 303


def test_submit_deletion_refuses_a_weight(
    results_client: FlaskClient, database_path: Path
) -> None:
    before = read_measure_table(database_path), read_values(database_path)
    assert read_deletion_fields(results_client, 9) == {}
    # Une demande écrite à la main, avec le bon nom et le bon nombre.
    fields = {"label": "météo – pluie", "value_count": "1"}
    response = submit(results_client, "/measures/9/deletion", **fields)
    assert response.status_code == 409
    assert re.findall(r"<li>(.*?)</li>", response.text) == ["météo – température"]
    after = read_measure_table(database_path), read_values(database_path)
    assert after == before


def test_submit_deletion_twice_says_that_the_measure_is_gone(
    summary_client: FlaskClient,
) -> None:
    page, fields = "/measures/10/deletion", read_deletion_fields(summary_client, 10)
    assert submit(summary_client, page, **fields).status_code == 303
    response = submit(summary_client, page, **fields)
    assert response.status_code == 404
    assert "elle est déjà supprimée" in read_main(response.text)


def test_submit_deletion_refuses_other_sites(
    summary_client: FlaskClient, database_path: Path
) -> None:
    before = read_measure_table(database_path)
    response = summary_client.post(
        "/measures/10/deletion",
        data=read_deletion_fields(summary_client, 10),
        headers={"Origin": "https://example.com"},
    )
    assert response.status_code == 403
    assert read_measure_table(database_path) == before


def test_measure_with_a_name_on_two_lines_can_be_deleted(
    summary_client: FlaskClient, database_path: Path
) -> None:
    """Le tableur permet un tel nom, et l'import le garde."""
    with closing(connect(database_path)) as connection, connection:
        _ = connection.execute("UPDATE measure SET name = 'a\nb' WHERE id = 10")
    fields = read_deletion_fields(summary_client, 10)
    # Un navigateur sépare les lignes ainsi.
    fields["label"] = fields["label"].replace("\n", "\r\n")
    response = submit(summary_client, "/measures/10/deletion", **fields)
    assert response.status_code == 303


def test_deleted_measure_can_be_created_again_with_another_type(
    results_client: FlaskClient, database_path: Path
) -> None:
    fields = read_deletion_fields(results_client, 3)
    assert submit(results_client, "/measures/3/deletion", **fields).status_code == 303
    new = {"group_id": "2", "name": "<b>pas</b>", "value_type": "text"}
    assert submit(results_client, "/measures", **new).status_code == 303
    id = [row[0] for row in read_measure_table(database_path)][-1]
    assert id not in [row[0] for row in read_values(database_path)]
    day = results_client.get("/days/2026-03-14").text
    assert ("&lt;b&gt;pas&lt;/b&gt;", "") in read_fields(day)


def test_day_opened_before_a_deletion_saves_its_other_values(
    results_client: FlaskClient, database_path: Path
) -> None:
    fields = read_deletion_fields(results_client, 3)
    assert submit(results_client, "/measures/3/deletion", **fields).status_code == 303
    # La page montrait encore « pas », et l'envoie avec le reste.
    comments = {"positive-comments": "vu"}
    day = {"measure-3": "8", "measure-10": "4", "measure-1": "11", **comments}
    assert submit_day(results_client, "2026-03-14", **day).status_code == 303
    entry = read_entry(database_path, date(2026, 3, 14))
    assert entry["comments"]["positive"] == ["vu"]
    assert (entry["values"][1], entry["values"][10]) == (11, 4)
    assert 3 not in entry["values"]


def read_groups(client: FlaskClient) -> list[str]:
    html = client.get("/measures").text.partition("<section>")[2]
    return re.findall(r"<h2>(.*?)</h2>", html)


def test_only_an_empty_group_leads_to_its_deletion(
    summary_client: FlaskClient,
) -> None:
    html = summary_client.get("/measures").text
    links = re.findall(r'<a href="(/measure-groups/.*?)" aria-label="(.*?)">', html)
    assert links == [("/measure-groups/3/deletion", "jeux : supprimer le groupe")]


def test_submit_deletion_removes_an_empty_group(
    summary_client: FlaskClient, database_path: Path
) -> None:
    measures = read_measure_table(database_path)
    page = "/measure-groups/3/deletion"
    response = summary_client.get(page)
    assert response.status_code == 200
    assert "Groupe à supprimer : jeux" in read_main(response.text)
    assert '<input type="hidden" name="name" value="jeux">' in response.text
    # Ouvrir la page ne supprime rien.
    assert read_groups(summary_client) == ["sport", "météo", "jeux"]
    response = submit(summary_client, page, name="jeux")
    assert response.status_code == 303
    html = summary_client.get(response.location).text
    assert '<p role="status">Groupe supprimé : jeux</p>' in html
    for url in ("/measures", "/measure-settings", "/evolution"):
        assert "jeux" not in summary_client.get(url).text
    assert read_measure_table(database_path) == measures
    # Un second envoi, comme un double clic, dit que c'est déjà fait.
    response = submit(summary_client, page, name="jeux")
    assert response.status_code == 404
    assert "il est déjà supprimé" in read_main(response.text)


def test_submit_deletion_keeps_a_group_filled_since(
    summary_client: FlaskClient,
) -> None:
    new = {"group_id": "3", "name": "échecs", "value_type": "number", "decimals": "0"}
    assert submit(summary_client, "/measures", **new).status_code == 303
    page = "/measure-groups/3/deletion"
    response = submit(summary_client, page, name="jeux")
    assert response.status_code == 409
    for text in (response.text, summary_client.get(page).text):
        assert "« jeux » ne peut pas être supprimé" in read_main(text)
        assert "<button>" not in text
    assert read_groups(summary_client) == ["sport", "météo", "jeux"]


def test_submit_deletion_asks_again_for_a_renamed_group(
    summary_client: FlaskClient,
) -> None:
    fields = read_settings_page(summary_client) | {"group_name-3": "échecs"}
    assert submit(summary_client, "/measure-settings", **fields).status_code == 303
    response = submit(summary_client, "/measure-groups/3/deletion", name="jeux")
    assert response.status_code == 409
    text = read_main(response.text)
    assert "Rien n'a été supprimé" in text
    assert "Groupe à supprimer : échecs" in text
    assert read_groups(summary_client) == ["sport", "météo", "échecs"]


def test_submit_group_deletion_refuses_other_sites(
    summary_client: FlaskClient,
) -> None:
    response = summary_client.post(
        "/measure-groups/3/deletion",
        data={"name": "jeux"},
        headers={"Origin": "https://example.com"},
    )
    assert response.status_code == 403
    assert read_groups(summary_client) == ["sport", "météo", "jeux"]
