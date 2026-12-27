import sqlite3
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path

import pytest

from vidimost import database
from vidimost.database import (
    choose_path,
    connect,
    create_database,
    prepare_database,
)
from vidimost.errors import StartupError

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "docs/datamodel/schema.sql"


def read_rows(connection: sqlite3.Connection, query: str) -> list[object]:
    rows: Iterator[object] = connection.execute(query)
    return list(rows)


def read_schema(connection: sqlite3.Connection) -> list[object]:
    return read_rows(
        connection, "SELECT type, name, tbl_name, sql FROM sqlite_schema ORDER BY name"
    )


def read_mode(path: Path) -> int:
    return path.stat().st_mode & 0o777


@pytest.fixture
def default_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "data" / "vidimost.db"
    monkeypatch.setattr(database, "DEFAULT_PATH", path)
    return path


def test_choose_path_uses_default_file_without_variable(default_path: Path) -> None:
    assert choose_path({}) == default_path


def test_choose_path_uses_file_named_by_variable() -> None:
    assert choose_path({"VIDIMOST_DB": "/tmp/essai.db"}) == Path("/tmp/essai.db")


def test_choose_path_makes_relative_path_absolute() -> None:
    assert choose_path({"VIDIMOST_DB": "essai.db"}) == Path.cwd() / "essai.db"


def test_migrations_lead_to_documented_schema() -> None:
    with (
        closing(sqlite3.connect(":memory:")) as migrated,
        closing(sqlite3.connect(":memory:")) as documented,
    ):
        database.apply_migrations(migrated)
        _ = documented.executescript(SCHEMA_PATH.read_text("utf-8"))
        assert read_schema(migrated) == read_schema(documented) != []


def test_create_database_marks_file_and_keeps_it_private(tmp_path: Path) -> None:
    path = tmp_path / "essai.db"
    create_database(path)
    assert read_mode(path) == 0o600
    with closing(sqlite3.connect(path)) as connection:
        assert read_rows(connection, "PRAGMA application_id") == [(0x56494449,)]
        assert read_rows(connection, "PRAGMA user_version") == [(1,)]


@pytest.fixture
def broken_migrations(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    folder = tmp_path / "migrations"
    folder.mkdir()
    _ = (folder / "0001_broken.sql").write_text("CREATE TABLE a (b); ERREUR;")
    monkeypatch.setattr(database, "MIGRATIONS_FOLDER", folder)


@pytest.mark.usefixtures("broken_migrations")
def test_create_database_leaves_nothing_after_failed_migration(tmp_path: Path) -> None:
    path = tmp_path / "essai.db"
    with pytest.raises(sqlite3.OperationalError):
        create_database(path)
    assert not path.exists()


@pytest.mark.usefixtures("broken_migrations")
def test_prepare_database_refuses_file_left_by_interrupted_creation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def keep_file(_path: Path) -> None:
        """Un programme tué net n'a pas le temps d'effacer le fichier."""

    monkeypatch.setattr(Path, "unlink", keep_file)
    path = tmp_path / "essai.db"
    with pytest.raises(sqlite3.OperationalError):
        create_database(path)
    with pytest.raises(StartupError, match="n'est pas une base de Vidimost"):
        prepare_database(path)


def test_connect_rejects_measure_of_unknown_group(tmp_path: Path) -> None:
    path = tmp_path / "essai.db"
    create_database(path)
    with (
        closing(connect(path)) as connection,
        pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"),
    ):
        _ = connection.execute(
            "INSERT INTO measure (group_id, name, position, value_type)"
            + " VALUES (1, 'ville', 1, 'text')"
        )


def test_connect_does_not_create_missing_file(tmp_path: Path) -> None:
    path = tmp_path / "disparu.db"
    with pytest.raises(sqlite3.OperationalError):
        _ = connect(path)
    assert not path.exists()


def test_prepare_database_creates_private_default_folder(default_path: Path) -> None:
    prepare_database(default_path)
    assert default_path.exists()
    assert read_mode(default_path.parent) == 0o700


def test_prepare_database_ignores_default_file_when_another_is_named(
    default_path: Path, tmp_path: Path
) -> None:
    prepare_database(choose_path({"VIDIMOST_DB": str(tmp_path / "essai.db")}))
    assert (tmp_path / "essai.db").exists()
    assert not default_path.parent.exists()


def test_prepare_database_keeps_existing_data(tmp_path: Path) -> None:
    path = tmp_path / "essai.db"
    prepare_database(path)
    with closing(sqlite3.connect(path)) as connection, connection:
        _ = connection.execute(
            "INSERT INTO measure_group (name, position) VALUES ('Météo', 1)"
        )
    before = path.read_bytes()
    prepare_database(path)
    assert path.read_bytes() == before


def assert_refused(path: Path, message: str) -> None:
    before = path.read_bytes()
    with pytest.raises(StartupError) as raised:
        prepare_database(path)
    assert str(raised.value) == message
    assert path.read_bytes() == before
    assert list(path.parent.iterdir()) == [path]


@pytest.mark.parametrize("content", [b"", b"Une liste de courses\n" * 20])
def test_prepare_database_refuses_ordinary_file(tmp_path: Path, content: bytes) -> None:
    path = tmp_path / "notes.txt"
    _ = path.write_bytes(content)
    assert_refused(path, f"{path} n'est pas une base de Vidimost.")


def test_prepare_database_refuses_database_of_another_program(tmp_path: Path) -> None:
    path = tmp_path / "autre.db"
    with closing(sqlite3.connect(path)) as connection:
        _ = connection.executescript("CREATE TABLE a (b); PRAGMA user_version = 1;")
    assert_refused(path, f"{path} n'est pas une base de Vidimost.")


def test_prepare_database_refuses_newer_database(tmp_path: Path) -> None:
    path = tmp_path / "essai.db"
    create_database(path)
    with closing(sqlite3.connect(path)) as connection:
        _ = connection.execute("PRAGMA user_version = 9999")
    assert_refused(
        path, f"la base {path} vient d'une version plus récente de Vidimost."
    )


def test_prepare_database_refuses_read_only_file(tmp_path: Path) -> None:
    path = tmp_path / "essai.db"
    create_database(path)
    path.chmod(0o400)
    assert_refused(
        path, f"le fichier {path} n'est pas accessible en lecture et en écriture."
    )


def test_prepare_database_refuses_folder_as_file(tmp_path: Path) -> None:
    with pytest.raises(StartupError, match="n'est pas une base de Vidimost"):
        prepare_database(tmp_path)


def test_prepare_database_refuses_broken_link(tmp_path: Path) -> None:
    path = tmp_path / "essai.db"
    path.symlink_to(tmp_path / "disparu.db")
    with pytest.raises(StartupError, match="n'est pas une base de Vidimost"):
        prepare_database(path)


def test_prepare_database_does_not_create_missing_folder(tmp_path: Path) -> None:
    folder = tmp_path / "absent"
    with pytest.raises(StartupError, match=f"{folder} n'existe pas"):
        prepare_database(folder / "essai.db")
    assert not folder.exists()


@pytest.fixture
def read_only_folder(tmp_path: Path) -> Iterator[Path]:
    folder = tmp_path / "protégé"
    folder.mkdir(mode=0o500)
    yield folder
    # Rend le dossier supprimable par pytest.
    folder.chmod(0o700)


def test_prepare_database_refuses_read_only_folder(read_only_folder: Path) -> None:
    with pytest.raises(
        StartupError, match=f"{read_only_folder} n'est pas accessible en écriture"
    ):
        prepare_database(read_only_folder / "essai.db")


def test_prepare_database_explains_why_default_folder_cannot_be_created(
    read_only_folder: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = read_only_folder / "data" / "vidimost.db"
    monkeypatch.setattr(database, "DEFAULT_PATH", path)
    with pytest.raises(
        StartupError, match=f"{read_only_folder} n'est pas accessible en écriture"
    ):
        prepare_database(path)
