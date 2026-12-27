import re
from contextlib import closing
from pathlib import Path

import pytest
from flask.testing import FlaskClient
from werkzeug.test import TestResponse

from vidimost.database import connect
from vidimost.repository import create_group
from vidimost.web import create_app

# Adresse complète ou relative au protocole, qui ferait sortir le navigateur.
EXTERNAL_URL = re.compile(r"(?:https?:)?//\w")
NOTHING_TRACKED = "Aucune mesure n'est encore suivie."


@pytest.fixture
def client(database_path: Path) -> FlaskClient:
    return create_app(database_path).test_client()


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
    # Les formulaires, avant la première section, ont aussi des titres.
    groups = html.partition("<section>")[2]
    cells: list[str] = re.findall(r"<(?:h2|td)>(.*?)</(?:h2|td)>", groups)
    return cells


def submit(client: FlaskClient, url: str, **fields: str) -> TestResponse:
    headers = {"Origin": "http://localhost"}
    return client.post(url, data=fields, headers=headers)


def test_home_names_product_and_says_nothing_is_tracked(client: FlaskClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "<h1>Vidimost</h1>" in response.text
    assert NOTHING_TRACKED in response.text


def test_home_is_silent_once_a_measure_exists(filled_client: FlaskClient) -> None:
    assert NOTHING_TRACKED not in filled_client.get("/").text


def test_home_links_to_measures(client: FlaskClient) -> None:
    assert '<a href="/measures">Mesures</a>' in client.get("/").text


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


@pytest.mark.parametrize("page", ["/", "/measures"])
def test_pages_reference_no_other_server(client: FlaskClient, page: str) -> None:
    assert EXTERNAL_URL.search(client.get(page).text) is None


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
    assert client.get("/", headers=headers).status_code == 200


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
def test_home_is_served_only_to_trusted_hosts(
    client: FlaskClient, host: str, status: int
) -> None:
    assert client.get("/", headers={"Host": host}).status_code == status
