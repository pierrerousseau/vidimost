"""Fichier de données de Vidimost."""

import os
import sqlite3
from collections.abc import Generator, Mapping
from contextlib import closing, contextmanager
from datetime import date
from itertools import chain, count
from pathlib import Path
from typing import cast

from vidimost.errors import StartupError

# Fichier habituel, dans le dossier du projet (ADR-0007).
DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "vidimost.db"
# Variable d'environnement qui désigne un autre fichier.
PATH_VARIABLE = "VIDIMOST_DB"
# Scripts SQL appliqués dans l'ordre de leur numéro : 0001_initial.sql, etc.
MIGRATIONS_FOLDER = Path(__file__).resolve().parent / "migrations"
# Marque des bases de Vidimost, lue par SQLite dans l'en-tête du fichier : « VIDI ».
APPLICATION_ID = 0x56494449
# En-tête d'une base SQLite : https://www.sqlite.org/fileformat.html
HEADER_SIZE = 100
HEADER_START = b"SQLite format 3\x00"
# Position des deux nombres qui servent au contrôle, écrits sur 4 octets.
USER_VERSION_BYTES = slice(60, 64)
APPLICATION_ID_BYTES = slice(68, 72)


def choose_path(environ: Mapping[str, str]) -> Path:
    path = environ.get(PATH_VARIABLE)
    # Un chemin absolu, pour que les messages disent où se trouve le fichier.
    return DEFAULT_PATH if path is None else Path(path).absolute()


def connect(path: Path) -> sqlite3.Connection:
    # Sans « mode=rw », SQLite remplacerait un fichier disparu par une base vide.
    connection = sqlite3.connect(f"{path.as_uri()}?mode=rw", uri=True)
    # Non contrôlées par défaut (ADR-0004).
    _ = connection.execute("PRAGMA foreign_keys = ON")
    # Donne accès aux colonnes par leur nom.
    connection.row_factory = sqlite3.Row
    return connection


def parse_version(migration: Path) -> int:
    return int(migration.name.split("_")[0])


def find_latest_version() -> int:
    return max(map(parse_version, MIGRATIONS_FOLDER.glob("*.sql")))


def read_version(connection: sqlite3.Connection) -> int:
    row = cast(tuple[int], connection.execute("PRAGMA user_version").fetchone())
    return row[0]


def read_migration(path: Path) -> str:
    # La marque et le numéro changent dans la même transaction que les tables :
    # une interruption ne laisse ni base incomplète mais acceptée, ni numéro faux.
    return (
        f"{path.read_text('utf-8')}\n"
        + f"PRAGMA application_id = {APPLICATION_ID};\n"
        + f"PRAGMA user_version = {parse_version(path)};"
    )


def apply_migrations(connection: sqlite3.Connection) -> None:
    """Applique toutes les migrations manquantes, ou aucune.

    Un échec à mi-chemin laisserait sinon une base entre deux versions, que ni
    l'ancien programme ni le nouveau ne sauraient lire.
    """
    version = read_version(connection)
    scripts = [
        read_migration(path)
        for path in sorted(MIGRATIONS_FOLDER.glob("*.sql"))
        if parse_version(path) > version
    ]
    # Valide la transaction ouverte par le script, ou l'annule en cas d'erreur.
    with connection:
        _ = connection.executescript("\n".join(["BEGIN;", *scripts]))


@contextmanager
def open_new_database(path: Path) -> Generator[sqlite3.Connection]:
    """Ouvre un fichier neuf, et l'efface si son contenu ne peut pas être écrit.

    Un fichier inachevé serait pris pour une vraie base, ou pour une vraie copie.
    """
    # SQLite créerait un fichier lisible par les autres utilisateurs de la machine.
    os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, mode=0o600))
    try:
        with closing(connect(path)) as connection:
            yield connection
    except BaseException as error:
        path.unlink()
        if (
            isinstance(error, sqlite3.OperationalError)
            and error.sqlite_errorcode == sqlite3.SQLITE_FULL
        ):
            raise StartupError(
                f"le disque est plein, le fichier {path} n'a pas pu être créé."
            ) from error
        raise


def create_database(path: Path) -> None:
    with open_new_database(path) as connection:
        apply_migrations(connection)


def choose_copy_path(path: Path, today: date) -> Path:
    name = f"{path.stem}-avant-mise-a-jour-{today}"
    suffixes = chain([""], (f"-{number}" for number in count(2)))
    candidates = (path.with_name(f"{name}{end}{path.suffix}") for end in suffixes)
    # Un lien vers un fichier disparu occupe aussi son nom.
    return next(path for path in candidates if not os.path.lexists(path))


def copy_database(path: Path, today: date) -> Path:
    """Copie la base à côté d'elle, sans remplacer de fichier (ADR-0004)."""
    copy_path = choose_copy_path(path, today)
    try:
        with (
            closing(connect(path)) as connection,
            open_new_database(copy_path) as copy,
        ):
            # Réserve la lecture : `backup` attendrait sans fin une base verrouillée
            # par un autre programme, alors qu'une lecture échoue après 5 s.
            _ = connection.execute("BEGIN")
            _ = read_version(connection)
            connection.backup(copy)
    except (OSError, sqlite3.Error) as error:
        raise StartupError(f"la copie de la base a échoué ({error}).") from error
    return copy_path


def check_folder(folder: Path) -> None:
    if not os.path.isdir(folder):
        raise StartupError(f"le dossier {folder} n'existe pas ou n'est pas accessible.")
    # SQLite crée un fichier temporaire à côté de la base à chaque écriture.
    if not os.access(folder, os.W_OK | os.X_OK):
        raise StartupError(f"le dossier {folder} n'est pas accessible en écriture.")


def check_database(path: Path) -> None:
    """Lit l'en-tête sans passer par SQLite, qui pourrait modifier le fichier.

    Ouvrir une base, même en lecture seule, peut créer des fichiers à côté d'elle,
    ou échouer si une coupure a interrompu une écriture.
    """
    if not path.is_file():
        raise StartupError(f"{path} n'est pas une base de Vidimost.")
    if not os.access(path, os.R_OK | os.W_OK):
        raise StartupError(
            f"le fichier {path} n'est pas accessible en lecture et en écriture."
        )
    with path.open("rb") as file:
        header = file.read(HEADER_SIZE)
    application_id = int.from_bytes(header[APPLICATION_ID_BYTES])
    if not header.startswith(HEADER_START) or application_id != APPLICATION_ID:
        raise StartupError(f"{path} n'est pas une base de Vidimost.")
    if int.from_bytes(header[USER_VERSION_BYTES]) > find_latest_version():
        raise StartupError(
            f"la base {path} vient d'une version plus récente de Vidimost."
        )


def is_outdated(path: Path) -> bool:
    """Lit le numéro avec SQLite, qui répare d'abord une écriture interrompue.

    Après une coupure pendant la mise à jour, l'en-tête du fichier peut déjà porter
    le nouveau numéro, alors que SQLite va revenir à l'ancienne version.
    """
    try:
        with closing(connect(path)) as connection:
            return read_version(connection) < find_latest_version()
    except sqlite3.Error as error:
        raise StartupError(f"la base {path} n'a pas pu être lue ({error}).") from error


def prepare_database(path: Path) -> None:
    folder = path.parent
    if path == DEFAULT_PATH and not folder.exists():
        check_folder(folder.parent)
        folder.mkdir(mode=0o700)
    check_folder(folder)
    # Un lien vers un fichier disparu compte comme un fichier existant.
    if os.path.lexists(path):
        check_database(path)
        if is_outdated(path):
            raise StartupError(
                f"la base {path} vient d'une version plus ancienne de Vidimost."
                + " Lancez « uv run vidimost update-database » pour la mettre à jour :"
                + " une copie est faite avant."
            )
    else:
        create_database(path)


def update_database(path: Path, today: date) -> Path | None:
    """Donne l'emplacement de la copie, ou `None` si la base était déjà à jour."""
    check_folder(path.parent)
    if not os.path.lexists(path):
        raise StartupError(
            f"le fichier {path} n'existe pas. Vidimost le crée à son premier lancement."
        )
    check_database(path)
    if not is_outdated(path):
        return None
    copy_path = copy_database(path, today)
    try:
        with closing(connect(path)) as connection:
            apply_migrations(connection)
    except sqlite3.Error as error:
        raise StartupError(
            f"une erreur est survenue ({error}). La base est restée dans son état"
            + f" d'avant, et sa copie est dans {copy_path}."
        ) from error
    return copy_path
