import sqlite3
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path

import pytest

from vidimost.database import apply_migrations, create_database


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
