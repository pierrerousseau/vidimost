import sqlite3
from collections.abc import Generator, Iterator
from contextlib import closing, contextmanager
from datetime import date
from pathlib import Path
from typing import cast

import pytest

from vidimost import database
from vidimost.database import (
    apply_migrations,
    check_database,
    choose_path,
    connect,
    copy_database,
    create_database,
    prepare_database,
    read_version,
    update_database,
)
from vidimost.errors import StartupError
from vidimost.repository import list_weather_measures

TODAY = date(2026, 12, 28)
SCHEMA_PATH = Path(__file__).resolve().parent.parent / "docs/datamodel/schema.sql"


def read_rows(connection: sqlite3.Connection, query: str) -> list[object]:
    rows: Iterator[object] = connection.execute(query)
    return list(rows)


def read_schema(connection: sqlite3.Connection) -> list[tuple[str, str]]:
    """Ignore les espaces, que SQLite change en ajoutant ou en retirant une colonne."""
    query = "SELECT name, sql FROM sqlite_schema ORDER BY name"
    rows = cast(list[tuple[str, str | None]], read_rows(connection, query))
    # Un index créé par SQLite pour une contrainte n'a pas de texte.
    return [(name, "".join((sql or "").split())) for name, sql in rows]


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
        apply_migrations(migrated)
        _ = documented.executescript(SCHEMA_PATH.read_text("utf-8"))
        assert read_schema(migrated) == read_schema(documented) != []


def test_create_database_marks_file_and_keeps_it_private(tmp_path: Path) -> None:
    path = tmp_path / "essai.db"
    create_database(path)
    assert read_mode(path) == 0o600
    with closing(sqlite3.connect(path)) as connection:
        assert read_rows(connection, "PRAGMA application_id") == [(0x56494449,)]
        assert read_rows(connection, "PRAGMA user_version") == [(6,)]


@pytest.fixture
def old_connection(migrations_folder: Path) -> Iterator[sqlite3.Connection]:
    """Base en version 1, avec une ligne."""
    _ = (migrations_folder / "0001_a.sql").write_text("CREATE TABLE a (b);")
    with closing(sqlite3.connect(":memory:")) as connection:
        apply_migrations(connection)
        with connection:
            _ = connection.execute("INSERT INTO a VALUES ('gardée')")
        yield connection


def test_apply_migrations_runs_only_missing_ones_in_order(
    old_connection: sqlite3.Connection, migrations_folder: Path
) -> None:
    _ = (migrations_folder / "0003_d.sql").write_text("ALTER TABLE a ADD COLUMN d;")
    _ = (migrations_folder / "0002_c.sql").write_text("ALTER TABLE a ADD COLUMN c;")
    apply_migrations(old_connection)
    assert read_rows(old_connection, "SELECT b, c, d FROM a") == [
        ("gardée", None, None)
    ]
    assert read_rows(old_connection, "SELECT name FROM pragma_table_info('a')") == [
        ("b",),
        ("c",),
        ("d",),
    ]
    assert read_version(old_connection) == 3


def test_apply_migrations_does_not_write_to_updated_database(
    old_connection: sqlite3.Connection,
) -> None:
    before = old_connection.serialize()
    apply_migrations(old_connection)
    assert old_connection.serialize() == before


@pytest.mark.parametrize("error", ["ERREUR;", "INSERT INTO absente VALUES (1);"])
def test_apply_migrations_changes_nothing_when_one_fails(
    old_connection: sqlite3.Connection, migrations_folder: Path, error: str
) -> None:
    _ = (migrations_folder / "0002_c.sql").write_text("ALTER TABLE a ADD COLUMN c;")
    broken_path = migrations_folder / "0003_d.sql"
    _ = broken_path.write_text(f"DELETE FROM a; {error}")
    before = old_connection.serialize()
    with pytest.raises(sqlite3.OperationalError):
        apply_migrations(old_connection)
    assert not old_connection.in_transaction
    assert old_connection.serialize() == before
    _ = broken_path.write_text("ALTER TABLE a ADD COLUMN d;")
    apply_migrations(old_connection)
    assert read_version(old_connection) == 3


@pytest.fixture
def broken_migrations(migrations_folder: Path) -> None:
    script = "CREATE TABLE a (b); ERREUR;"
    _ = (migrations_folder / "0001_broken.sql").write_text(script)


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


def fill_disk(monkeypatch: pytest.MonkeyPatch) -> None:
    """Empêche les fichiers neufs de grandir, comme un disque plein."""

    def connect_to_full_disk(path: Path) -> sqlite3.Connection:
        connection = connect(path)
        _ = connection.execute("PRAGMA max_page_count = 1")
        return connection

    monkeypatch.setattr(database, "connect", connect_to_full_disk)


def test_create_database_explains_full_disk(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fill_disk(monkeypatch)
    path = tmp_path / "essai.db"
    with pytest.raises(StartupError) as raised:
        create_database(path)
    assert str(raised.value) == (
        f"le disque est plein, le fichier {path} n'a pas pu être créé."
    )
    assert list(tmp_path.iterdir()) == []


@pytest.fixture
def filled_path(database_path: Path) -> Path:
    """Base avec une donnée."""
    with closing(connect(database_path)) as connection, connection:
        _ = connection.execute(
            "INSERT INTO measure_group (name, position) VALUES ('Météo', 1)"
        )
    return database_path


def dump(path: Path) -> list[str]:
    with closing(sqlite3.connect(path)) as connection:
        return list(connection.iterdump())


def test_copy_database_keeps_everything_and_stays_private(filled_path: Path) -> None:
    before = filled_path.read_bytes()
    copy_path = copy_database(filled_path, TODAY)
    assert copy_path == filled_path.with_name("essai-avant-mise-a-jour-2026-12-28.db")
    assert dump(copy_path) == dump(filled_path)
    assert "Météo" in "".join(dump(copy_path))
    # Contrôle la marque et le numéro de version, absents de `dump`.
    check_database(copy_path)
    with closing(connect(copy_path)) as connection:
        assert read_version(connection) == 6
    assert read_mode(copy_path) == 0o600
    assert filled_path.read_bytes() == before


def test_copy_database_never_replaces_a_file(filled_path: Path) -> None:
    folder = filled_path.parent
    first_path = folder / "essai-avant-mise-a-jour-2026-12-28.db"
    second_path = folder / "essai-avant-mise-a-jour-2026-12-28-2.db"
    _ = first_path.write_text("une copie plus ancienne")
    second_path.symlink_to(folder / "disparu.db")
    copy_path = copy_database(filled_path, TODAY)
    assert copy_path == folder / "essai-avant-mise-a-jour-2026-12-28-3.db"
    assert first_path.read_text() == "une copie plus ancienne"
    assert second_path.is_symlink()


def assert_copy_fails(path: Path, message: str) -> None:
    before = path.read_bytes()
    with pytest.raises(StartupError, match=message):
        _ = copy_database(path, TODAY)
    assert path.read_bytes() == before
    assert list(path.parent.iterdir()) == [path]


def test_copy_database_leaves_nothing_on_full_disk(
    filled_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fill_disk(monkeypatch)
    assert_copy_fails(filled_path, "le disque est plein, le fichier .*-2026-12-28.db")


def test_copy_database_explains_damaged_database(filled_path: Path) -> None:
    _ = filled_path.write_bytes(filled_path.read_bytes()[:5000])
    assert_copy_fails(filled_path, "la copie de la base a échoué")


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
    """Le lancement et la mise à jour refusent les mêmes fichiers."""
    before = path.read_bytes()
    with pytest.raises(StartupError) as raised:
        prepare_database(path)
    assert str(raised.value) == message
    with pytest.raises(StartupError) as raised:
        _ = update_database(path, TODAY)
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


def read_table_a(path: Path) -> list[object]:
    with closing(sqlite3.connect(path)) as connection:
        return read_rows(connection, "SELECT * FROM a")


def test_update_database_copies_then_updates(outdated_path: Path) -> None:
    copy_path = outdated_path.with_name("essai-avant-mise-a-jour-2026-12-28.db")
    assert update_database(outdated_path, TODAY) == copy_path
    assert read_table_a(copy_path) == [("gardée",)]
    assert read_table_a(outdated_path) == [("gardée", None)]


def test_update_database_does_nothing_when_up_to_date(filled_path: Path) -> None:
    before = filled_path.read_bytes()
    assert update_database(filled_path, TODAY) is None
    assert filled_path.read_bytes() == before
    assert list(filled_path.parent.iterdir()) == [filled_path]


def test_update_database_can_be_retried_after_failure(
    outdated_path: Path, migrations_folder: Path
) -> None:
    broken_path = migrations_folder / "0003_d.sql"
    _ = broken_path.write_text("ERREUR;")
    before = outdated_path.read_bytes()
    with pytest.raises(StartupError) as raised:
        _ = update_database(outdated_path, TODAY)
    first_copy_path = outdated_path.with_name("essai-avant-mise-a-jour-2026-12-28.db")
    assert "La base est restée dans son état d'avant" in str(raised.value)
    assert f"sa copie est dans {first_copy_path}." in str(raised.value)
    assert outdated_path.read_bytes() == before
    broken_path.unlink()
    assert update_database(outdated_path, TODAY) == outdated_path.with_name(
        "essai-avant-mise-a-jour-2026-12-28-2.db"
    )
    assert read_table_a(outdated_path) == [("gardée", None)]


def test_update_database_stops_when_copy_fails(
    outdated_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = outdated_path.read_bytes()
    fill_disk(monkeypatch)
    with pytest.raises(StartupError, match="le disque est plein"):
        _ = update_database(outdated_path, TODAY)
    assert outdated_path.read_bytes() == before
    assert list(outdated_path.parent.iterdir()) == [outdated_path]


def test_update_database_explains_damaged_database(filled_path: Path) -> None:
    # L'en-tête reste valable, mais pas la suite de la première page.
    before = filled_path.read_bytes()[:100] + b"\xff" * 5000
    _ = filled_path.write_bytes(before)
    with pytest.raises(StartupError, match="n'a pas pu être lue"):
        _ = update_database(filled_path, TODAY)
    assert filled_path.read_bytes() == before


def test_update_database_does_not_create_missing_file(tmp_path: Path) -> None:
    path = tmp_path / "disparu.db"
    with pytest.raises(StartupError, match=f"le fichier {path} n'existe pas"):
        _ = update_database(path, TODAY)
    assert list(tmp_path.iterdir()) == []


def test_update_database_does_not_create_missing_folder(tmp_path: Path) -> None:
    folder = tmp_path / "absent"
    with pytest.raises(StartupError, match=f"{folder} n'existe pas"):
        _ = update_database(folder / "essai.db", TODAY)
    assert not folder.exists()


def test_prepare_database_refuses_outdated_database(outdated_path: Path) -> None:
    before = outdated_path.read_bytes()
    with pytest.raises(StartupError) as raised:
        prepare_database(outdated_path)
    assert str(raised.value) == (
        f"la base {outdated_path} vient d'une version plus ancienne de Vidimost."
        + " Lancez « uv run vidimost update-database » pour la mettre à jour :"
        + " une copie est faite avant."
    )
    assert outdated_path.read_bytes() == before
    assert list(outdated_path.parent.iterdir()) == [outdated_path]


# Une ligne par table, telle que la version 1 l'enregistrait.
FIRST_VERSION_ROWS = """
INSERT INTO measure_group VALUES (1, 'Météo', 1);
INSERT INTO measure (id, group_id, name, position, value_type, unit, decimals)
    VALUES (1, 1, 'pluie', 1, 'number', 'mm', 1);
INSERT INTO measure (id, group_id, name, position, value_type)
    VALUES (2, 1, 'ciel', 2, 'text');
INSERT INTO measure_summary VALUES (1, 'number', 'mean');
INSERT INTO daily_entry VALUES ('2026-01-05', 'orage'), ('2026-01-06', NULL);
INSERT INTO daily_value VALUES (1, 'number', '2026-01-05', 12.5, NULL);
INSERT INTO daily_value VALUES (2, 'text', '2026-01-05', NULL, 'gris');
INSERT INTO daily_value VALUES (1, 'number', '2026-01-06', 0, NULL);
INSERT INTO period_comment VALUES ('week', '2026-01-05', 'semaine humide');
"""
MEASURE_COLUMNS = (
    "id, group_id, name, position, is_tracked, value_type, unit, decimals, weight_id"
)


def read_first_version_rows(connection: sqlite3.Connection) -> list[list[object]]:
    tables = "measure_group measure_summary daily_value"
    return [
        read_rows(connection, f"SELECT {MEASURE_COLUMNS} FROM measure"),
        read_rows(connection, "SELECT day FROM daily_entry"),
        *(read_rows(connection, f"SELECT * FROM {table}") for table in tables.split()),
    ]


@contextmanager
def use_old_migrations(
    folder: Path, version: int, monkeypatch: pytest.MonkeyPatch
) -> Generator[None]:
    """Limite les migrations à celles que connaissait cette version."""
    old_folder = folder / f"version-{version}"
    old_folder.mkdir()
    for migration in sorted(database.MIGRATIONS_FOLDER.glob("*.sql"))[:version]:
        script = migration.read_text("utf-8")
        _ = (old_folder / migration.name).write_text(script, "utf-8")
    with monkeypatch.context() as patch:
        patch.setattr(database, "MIGRATIONS_FOLDER", old_folder)
        yield


def create_old_database(
    path: Path, version: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    with use_old_migrations(path.parent, version, monkeypatch):
        create_database(path)


def test_first_version_is_updated_to_documented_schema_without_loss(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "essai.db"
    create_old_database(path, 1, monkeypatch)
    with closing(connect(path)) as connection:
        _ = connection.executescript(FIRST_VERSION_ROWS)
    with closing(sqlite3.connect(path)) as connection:
        before = read_first_version_rows(connection)
    assert all(before)

    assert update_database(path, TODAY) is not None
    prepare_database(path)
    with (
        closing(sqlite3.connect(path)) as connection,
        closing(sqlite3.connect(":memory:")) as documented,
    ):
        _ = documented.executescript(SCHEMA_PATH.read_text("utf-8"))
        assert read_schema(connection) == read_schema(documented)
        assert read_first_version_rows(connection) == before
        assert read_rows(
            connection,
            "SELECT DISTINCT low_color, middle_color, high_color,"
            + " low_threshold, middle_threshold, high_threshold FROM measure",
        ) == [(None,) * 6]


def test_second_version_keeps_its_colors_and_accepts_gray(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "essai.db"
    create_old_database(path, 2, monkeypatch)
    with closing(connect(path)) as connection:
        _ = connection.executescript(
            f"""
            {FIRST_VERSION_ROWS}
            UPDATE measure SET
                low_color = 'red', high_color = 'blue', low_threshold = -1.5
            WHERE id = 1;
            """
        )
    assert update_database(path, TODAY) is not None
    query = """
        SELECT low_color, middle_color, high_color, low_threshold
        FROM measure ORDER BY id
    """
    with closing(sqlite3.connect(path)) as connection:
        assert read_version(connection) == 6
        assert read_rows(connection, query) == [
            ("red", None, "blue", -1.5),
            (None, None, None, None),
        ]
        _ = connection.execute("UPDATE measure SET middle_color = 'gray' WHERE id = 1")


def test_third_version_has_its_day_comments_split_as_positive_ones(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "essai.db"
    create_old_database(path, 3, monkeypatch)
    comments = {
        "2026-01-05": "Lyon, genou",
        "2026-01-06": " , ,",
        "2026-01-07": " c\r\nb\n\na;d , b,c",
        "2026-01-08": None,
        "2026-01-09": ",",
    }
    with closing(connect(path)) as connection, connection:
        _ = connection.executemany(
            "INSERT INTO daily_entry VALUES (?, ?)", comments.items()
        )
        _ = connection.executescript(
            """
            INSERT INTO measure_group VALUES (1, 'Météo', 1);
            INSERT INTO measure (id, group_id, name, position, value_type, decimals)
                VALUES (1, 1, 'pluie', 1, 'number', 1);
            INSERT INTO daily_value VALUES (1, 'number', '2026-01-08', 1, NULL);
            INSERT INTO daily_value VALUES (1, 'number', '2026-01-09', 0, NULL);
            """
        )
    assert update_database(path, TODAY) is not None
    query = "SELECT * FROM daily_comment ORDER BY day, position"
    with closing(sqlite3.connect(path)) as connection:
        assert read_rows(connection, query) == [
            ("2026-01-05", "positive", "Lyon", 1),
            ("2026-01-05", "positive", "genou", 2),
            ("2026-01-07", "positive", "c", 1),
            ("2026-01-07", "positive", "b", 2),
            ("2026-01-07", "positive", "a;d", 3),
        ]
        # Le 6 n'avait que des virgules, sans aucune valeur.
        days = read_rows(connection, "SELECT day FROM daily_entry ORDER BY day")
        assert days == [(day,) for day in comments if day != "2026-01-06"]


def read_tables(path: Path) -> dict[str, list[object]]:
    """Rend toutes les lignes de chaque table."""
    query = "SELECT name FROM sqlite_schema WHERE type = 'table' ORDER BY name"
    with closing(sqlite3.connect(path)) as connection:
        names = cast(list[tuple[str]], read_rows(connection, query))
        return {
            name: read_rows(connection, f"SELECT * FROM {name}") for (name,) in names
        }


def test_fourth_version_loses_only_its_period_comments(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "essai.db"
    create_old_database(path, 1, monkeypatch)
    with closing(connect(path)) as connection:
        _ = connection.executescript(FIRST_VERSION_ROWS)
    with (
        use_old_migrations(tmp_path, 4, monkeypatch),
        closing(connect(path)) as connection,
    ):
        apply_migrations(connection)
    before = read_tables(path)
    assert all(before.values())

    with use_old_migrations(tmp_path, 5, monkeypatch):
        copy_path = update_database(path, TODAY)
    assert copy_path is not None
    assert read_tables(copy_path) == before
    assert before.pop("period_comment") == [("week", "2026-01-05", "semaine humide")]
    assert read_tables(path) == before


def test_fifth_version_keeps_everything_and_imports_no_weather(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "essai.db"
    create_old_database(path, 1, monkeypatch)
    with closing(connect(path)) as connection:
        _ = connection.executescript(FIRST_VERSION_ROWS)
    with (
        use_old_migrations(tmp_path, 5, monkeypatch),
        closing(connect(path)) as connection,
    ):
        apply_migrations(connection)
    before = read_tables(path)
    assert all(before.values())

    assert update_database(path, TODAY) is not None
    with closing(connect(path)) as connection:
        assert list_weather_measures(connection) == {}
        # Sans la nouvelle colonne, rien ne doit distinguer la base de l'ancienne.
        _ = connection.executescript(
            """
            DROP INDEX measure_weather_column_idx;
            ALTER TABLE measure DROP COLUMN weather_column;
            """
        )
    assert read_tables(path) == before


def insert_measure(connection: sqlite3.Connection, settings: dict[str, object]) -> None:
    columns = {"group_id": 1, "name": "pluie", "position": 1, **settings}
    marks = ", ".join("?" * len(columns))
    _ = connection.execute("INSERT INTO measure_group VALUES (1, 'Météo', 1)")
    _ = connection.execute(
        f"INSERT INTO measure ({', '.join(columns)}) VALUES ({marks})",
        tuple(columns.values()),
    )


NUMBER: dict[str, object] = {"value_type": "number", "decimals": 1}
TEXT: dict[str, object] = {"value_type": "text"}


@pytest.mark.parametrize(
    "settings",
    [
        {"low_color": "red", "middle_color": "yellow", "high_color": "green"},
        {"low_threshold": -1, "middle_threshold": 0, "high_threshold": 1.5},
        {"low_threshold": 0, "high_threshold": 1},
        {"middle_threshold": 0},
        {"high_color": "blue", "low_threshold": 3},
        {"low_color": "gray", "middle_color": "gray", "high_color": "gray"},
    ],
)
def test_measure_accepts_any_part_of_color_settings(
    connection: sqlite3.Connection, settings: dict[str, object]
) -> None:
    insert_measure(connection, NUMBER | settings)


@pytest.mark.parametrize(
    "settings",
    [
        *(NUMBER | {f"{place}_color": "pink"} for place in ("low", "middle", "high")),
        *(TEXT | {f"{place}_color": "red"} for place in ("low", "middle", "high")),
        *(TEXT | {f"{place}_threshold": 1} for place in ("low", "middle", "high")),
        NUMBER | {"low_threshold": 1, "middle_threshold": 1},
        NUMBER | {"middle_threshold": 2, "high_threshold": 1},
        NUMBER | {"low_threshold": 2, "high_threshold": 2},
        NUMBER | {"weather_column": "wind_speed_10m_max"},
        TEXT | {"weather_column": "weather_code"},
    ],
)
def test_measure_refuses_wrong_settings(
    connection: sqlite3.Connection, settings: dict[str, object]
) -> None:
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        insert_measure(connection, settings)
