import re

import pytest

from vidimost.web import create_app

# Adresse complète ou relative au protocole, qui ferait sortir le navigateur.
EXTERNAL_URL = re.compile(r"(?:https?:)?//\w")


def test_home_names_product_and_says_nothing_is_tracked() -> None:
    response = create_app().test_client().get("/")
    assert response.status_code == 200
    assert "<h1>Vidimost</h1>" in response.text
    assert "Aucune mesure n'est encore suivie." in response.text


def test_home_references_no_other_server() -> None:
    response = create_app().test_client().get("/")
    assert EXTERNAL_URL.search(response.text) is None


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
def test_home_is_served_only_to_trusted_hosts(host: str, status: int) -> None:
    response = create_app().test_client().get("/", headers={"Host": host})
    assert response.status_code == status
