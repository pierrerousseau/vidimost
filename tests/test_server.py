import socket
from typing import cast

import pytest

from vidimost.errors import StartupError
from vidimost.server import HOST, open_listener

# Demande au système de choisir un port libre.
ANY_PORT = 0


def read_address(listener: socket.socket) -> tuple[str, int]:
    return cast(tuple[str, int], listener.getsockname())


def test_open_listener_listens_on_this_machine_only() -> None:
    with open_listener(ANY_PORT) as listener:
        assert read_address(listener)[0] == "127.0.0.1"


def test_open_listener_names_port_already_in_use() -> None:
    with open_listener(ANY_PORT) as listener:
        port = read_address(listener)[1]
        with pytest.raises(StartupError, match=f"port {port} est déjà pris"):
            _ = open_listener(port)


def test_open_listener_can_reopen_port_after_closing() -> None:
    with open_listener(ANY_PORT) as listener:
        port = read_address(listener)[1]
        with socket.create_connection((HOST, port)):
            listener.accept()[0].close()
    open_listener(port).close()
