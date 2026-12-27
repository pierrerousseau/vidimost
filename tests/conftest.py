from pathlib import Path

import pytest

from vidimost.database import create_database


@pytest.fixture
def database_path(tmp_path: Path) -> Path:
    path = tmp_path / "essai.db"
    create_database(path)
    return path
