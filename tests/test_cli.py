import socket
import sqlite3
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path
from typing import cast

import pytest

from vidimost import cli, database
from vidimost.server import open_listener

# Demande au système de choisir un port libre.
ANY_PORT = 0


def run(monkeypatch: pytest.MonkeyPatch, *arguments: str) -> int:
    monkeypatch.setattr("sys.argv", ["vidimost", *arguments])
    return cli.main()


@pytest.fixture
def used_port(monkeypatch: pytest.MonkeyPatch) -> Iterator[int]:
    """Port déjà pris, comme quand Vidimost est ouvert."""
    with open_listener(ANY_PORT) as listener:
        port = cast(tuple[str, int], listener.getsockname())[1]
        monkeypatch.setattr(cli, "PORT", port)
        yield port


@pytest.fixture
def chosen_path(outdated_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Base en retard, désignée par la variable d'environnement."""
    monkeypatch.setattr(cli, "PORT", ANY_PORT)
    monkeypatch.setenv("VIDIMOST_DB", str(outdated_path))
    return outdated_path


def test_main_explains_why_it_cannot_start(
    used_port: int,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert run(monkeypatch) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        f"Vidimost ne peut pas démarrer : le port {used_port} est déjà pris,"
        + " peut-être par Vidimost, déjà lancé."
        + " Arrêtez d'abord le programme qui l'utilise.\n"
    )


def test_update_says_where_copy_is_then_that_nothing_is_left_to_do(
    chosen_path: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    default_path = tmp_path / "data" / "vidimost.db"
    monkeypatch.setattr(database, "DEFAULT_PATH", default_path)
    assert run(monkeypatch, "update-database") == 0
    copy_path = next(chosen_path.parent.glob("essai-avant-mise-a-jour-*.db"))
    assert capsys.readouterr().out == (
        f"La base est à jour.\nCopie de la base avant sa mise à jour : {copy_path}\n"
    )
    with closing(sqlite3.connect(chosen_path)) as connection:
        rows: Iterator[object] = connection.execute("SELECT * FROM a")
        assert list(rows) == [("gardée", None)]
    assert not default_path.parent.exists()

    assert run(monkeypatch, "update-database") == 0
    assert capsys.readouterr().out == "La base est déjà à jour.\n"
    assert len(list(chosen_path.parent.iterdir())) == 2


def test_update_refuses_while_vidimost_is_open(
    chosen_path: Path,
    used_port: int,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    before = chosen_path.read_bytes()
    assert run(monkeypatch, "update-database") == 1
    assert capsys.readouterr().err == (
        f"La base n'a pas été mise à jour : le port {used_port} est déjà pris,"
        + " peut-être par Vidimost, déjà lancé."
        + " Arrêtez d'abord le programme qui l'utilise.\n"
    )
    assert chosen_path.read_bytes() == before
    assert list(chosen_path.parent.iterdir()) == [chosen_path]


@pytest.mark.parametrize(
    "arguments", [["update"], ["--help"], ["update-database", "essai.db"]]
)
def test_main_lists_commands_instead_of_starting(
    chosen_path: Path,
    arguments: list[str],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def refuse_connection(_port: int) -> socket.socket:
        raise AssertionError("Aucune commande ne doit être exécutée.")

    monkeypatch.setattr(cli, "open_listener", refuse_connection)
    assert run(monkeypatch, *arguments) == 1
    message = capsys.readouterr().err
    assert "  uv run vidimost  " in message
    assert "  uv run vidimost update-database  " in message
    assert list(chosen_path.parent.iterdir()) == [chosen_path]
