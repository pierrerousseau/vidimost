import pytest

from vidimost import cli
from vidimost.errors import StartupError


def test_main_explains_why_it_cannot_start(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def refuse_port(port: int) -> None:
        raise StartupError(f"le port {port} est déjà pris.")

    monkeypatch.setattr(cli, "open_listener", refuse_port)
    assert cli.main() == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "Vidimost ne peut pas démarrer : le port 8000 est déjà pris.\n"
    )
