import os
import sys

import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import database.db as db  # noqa: E402


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """Point the data layer at a throwaway database file."""
    path = str(tmp_path / "test.db")
    monkeypatch.setattr(db, "DB_PATH", path)
    yield path


@pytest.fixture
def seeded_db(temp_db):
    db.init_db()
    db.seed_db()
    yield temp_db
