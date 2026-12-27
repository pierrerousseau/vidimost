"""Fichier de données de Vidimost."""

import os
import sqlite3
from collections.abc import Mapping
from contextlib import closing
from pathlib import Path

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


def apply_migrations(connection: sqlite3.Connection) -> None:
    for path in sorted(MIGRATIONS_FOLDER.glob("*.sql")):
        # La marque et le numéro changent dans la même transaction que les tables :
        # une interruption ne laisse ni base incomplète mais acceptée, ni numéro faux.
        _ = connection.executescript(
            f"BEGIN;\n{path.read_text('utf-8')}\n"
            + f"PRAGMA application_id = {APPLICATION_ID};\n"
            + f"PRAGMA user_version = {parse_version(path)};\nCOMMIT;"
        )


def create_database(path: Path) -> None:
    # SQLite créerait un fichier lisible par les autres utilisateurs de la machine.
    os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, mode=0o600))
    try:
        with closing(connect(path)) as connection:
            apply_migrations(connection)
    except BaseException:
        # Une base inachevée serait prise pour la vraie au démarrage suivant.
        path.unlink()
        raise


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
    latest_version = max(map(parse_version, MIGRATIONS_FOLDER.glob("*.sql")))
    if int.from_bytes(header[USER_VERSION_BYTES]) > latest_version:
        raise StartupError(
            f"la base {path} vient d'une version plus récente de Vidimost."
        )


def prepare_database(path: Path) -> None:
    folder = path.parent
    if path == DEFAULT_PATH and not folder.exists():
        check_folder(folder.parent)
        folder.mkdir(mode=0o700)
    check_folder(folder)
    # Un lien vers un fichier disparu compte comme un fichier existant.
    if os.path.lexists(path):
        check_database(path)
    else:
        create_database(path)
