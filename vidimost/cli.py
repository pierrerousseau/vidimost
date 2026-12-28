"""Commande `vidimost`."""

import os
import sys
from contextlib import closing
from datetime import date

from vidimost.database import choose_path, prepare_database, update_database
from vidimost.errors import StartupError
from vidimost.server import HOST, open_listener, serve
from vidimost.web import create_app

PORT = 8000
USAGE = """Cette commande n'existe pas. Les commandes possibles sont :
  uv run vidimost                  ouvre Vidimost
  uv run vidimost update-database  met à jour la base, après en avoir fait une copie"""


def start() -> int:
    try:
        listener = open_listener(PORT)
        database_path = choose_path(os.environ)
        prepare_database(database_path)
    except StartupError as error:
        print(f"Vidimost ne peut pas démarrer : {error}", file=sys.stderr)
        return 1
    print(f"Vidimost est ouvert à l'adresse http://{HOST}:{PORT}", flush=True)
    print("Ctrl+C pour l'arrêter.", flush=True)
    serve(create_app(database_path), listener)
    return 0


def update() -> int:
    try:
        # Le port reste pris pendant la mise à jour : Vidimost ne peut donc pas être
        # ouvert, ni la commande lancée deux fois en même temps.
        with closing(open_listener(PORT)):
            copy_path = update_database(choose_path(os.environ), date.today())
    except StartupError as error:
        print(f"La base n'a pas été mise à jour : {error}", file=sys.stderr)
        return 1
    if copy_path is None:
        print("La base est déjà à jour.")
    else:
        print("La base est à jour.")
        print(f"Copie de la base avant sa mise à jour : {copy_path}")
    return 0


def main() -> int:
    match sys.argv[1:]:
        case []:
            return start()
        case ["update-database"]:
            return update()
        case _:
            print(USAGE, file=sys.stderr)
            return 1
