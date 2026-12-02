"""Shared pytest fixtures for 09-judicial-transparency."""

import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.initialise_db import seed_database
from src.database.connection import get_connection


@pytest.fixture()
def seeded_db_path(tmp_path: Path) -> Path:
    db_path = tmp_path / "test_transparency.db"
    seed_database(db_path)
    return db_path


@pytest.fixture()
def db_conn(seeded_db_path: Path):
    with get_connection(seeded_db_path) as conn:
        yield conn
