"""Commande `vidimost`."""

import os
import sys

from vidimost.database import choose_path, prepare_database
from vidimost.errors import StartupError
from vidimost.server import HOST, open_listener, serve
from vidimost.web import create_app

PORT = 8000


def main() -> int:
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
