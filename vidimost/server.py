"""Sert les pages avec Gunicorn, sur cette machine seulement."""

import errno
import socket
from collections.abc import Callable, Iterable
from typing import override

from flask import Flask
from gunicorn.app.base import BaseApplication

from vidimost.errors import StartupError

# Adresse de la machine elle-même, injoignable depuis le réseau.
HOST = "127.0.0.1"
# Connexions en attente acceptées par le système.
BACKLOG = 64
# Un navigateur peut ouvrir des connexions sans rien y envoyer. Avec un seul fil
# d'exécution, l'une d'elles suffirait à bloquer la page.
THREAD_COUNT = 4


class Server(BaseApplication):
    """Gunicorn ne se lance depuis un programme que par héritage de cette classe."""

    def __init__(self, app: Flask, listener: socket.socket) -> None:
        self.app: Flask = app
        self.listener: socket.socket = listener
        super().__init__()

    @override
    def load_config(self) -> None:
        settings = {
            "bind": f"fd://{self.listener.fileno()}",
            "threads": THREAD_COUNT,
            "loglevel": "warning",
            "control_socket_disable": True,
        }
        for name, value in settings.items():
            self.cfg.set(name, value)

    @override
    def load(self) -> Callable[..., Iterable[bytes]]:
        return self.app


def open_listener(port: int) -> socket.socket:
    """Ouvre le port avant Gunicorn, qui insisterait 5 s et répondrait en anglais."""
    listener = socket.socket()
    # Permet de relancer le programme juste après l'avoir arrêté.
    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        listener.bind((HOST, port))
        listener.listen(BACKLOG)
    except OSError as error:
        listener.close()
        if error.errno != errno.EADDRINUSE:
            raise
        raise StartupError(
            f"le port {port} est déjà pris, peut-être par Vidimost, déjà lancé."
            + " Arrêtez d'abord le programme qui l'utilise."
        ) from error
    return listener


def serve(app: Flask, listener: socket.socket) -> None:
    Server(app, listener).run()
