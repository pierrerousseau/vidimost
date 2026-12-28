import sqlite3
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path

import pytest

from vidimost import database
from vidimost.database import apply_migrations, connect, create_database


@pytest.fixture
def database_path(tmp_path: Path) -> Path:
    path = tmp_path / "essai.db"
    create_database(path)
    return path


@pytest.fixture
def connection() -> Iterator[sqlite3.Connection]:
    """Base en mémoire, réglée comme le fait `connect` pour un fichier."""
    with closing(sqlite3.connect(":memory:")) as connection:
        _ = connection.execute("PRAGMA foreign_keys = ON")
        connection.row_factory = sqlite3.Row
        apply_migrations(connection)
        yield connection


@pytest.fixture
def migrations_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Dossier où chaque test écrit ses propres migrations."""
    folder = tmp_path / "migrations"
    folder.mkdir()
    monkeypatch.setattr(database, "MIGRATIONS_FOLDER", folder)
    return folder


@pytest.fixture
def outdated_path(tmp_path: Path, migrations_folder: Path) -> Path:
    """Base en version 1 avec une donnée, alors que la version 2 existe."""
    _ = (migrations_folder / "0001_a.sql").write_text("CREATE TABLE a (b);")
    folder = tmp_path / "données"
    folder.mkdir()
    path = folder / "essai.db"
    create_database(path)
    with closing(connect(path)) as connection, connection:
        _ = connection.execute("INSERT INTO a VALUES ('gardée')")
    _ = (migrations_folder / "0002_c.sql").write_text("ALTER TABLE a ADD COLUMN c;")
    return path
