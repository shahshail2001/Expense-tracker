import re
import sqlite3
from datetime import date

import pytest
from werkzeug.security import check_password_hash

import database.db as db


def test_tables_exist(seeded_db):
    conn = db.get_db()
    names = {
        row["name"]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
    }
    conn.close()
    assert {"users", "expenses"} <= names


def test_schema_columns(seeded_db):
    conn = db.get_db()
    users = {r["name"]: (r["type"], r["notnull"]) for r in conn.execute("PRAGMA table_info(users)")}
    expenses = {r["name"]: (r["type"], r["notnull"]) for r in conn.execute("PRAGMA table_info(expenses)")}
    conn.close()

    assert users == {
        "id": ("INTEGER", 0),
        "name": ("TEXT", 1),
        "email": ("TEXT", 1),
        "password_hash": ("TEXT", 1),
        "created_at": ("TEXT", 0),
    }
    assert expenses == {
        "id": ("INTEGER", 0),
        "user_id": ("INTEGER", 1),
        "amount": ("REAL", 1),
        "category": ("TEXT", 1),
        "date": ("TEXT", 1),
        "description": ("TEXT", 0),
        "created_at": ("TEXT", 0),
    }


def test_row_factory(seeded_db):
    conn = db.get_db()
    assert conn.row_factory is sqlite3.Row
    row = conn.execute("SELECT email FROM users").fetchone()
    conn.close()
    assert row["email"] == "demo@spendly.com"


def test_foreign_keys_on(temp_db):
    conn = db.get_db()
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    conn.close()


def test_init_db_idempotent(temp_db):
    db.init_db()
    db.init_db()


def test_seed_once(seeded_db):
    db.seed_db()
    db.seed_db()
    conn = db.get_db()
    assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0] == 8
    conn.close()


def test_eight_expenses_linked_to_demo_user(seeded_db):
    conn = db.get_db()
    user_id = conn.execute(
        "SELECT id FROM users WHERE email = ?", ("demo@spendly.com",)
    ).fetchone()["id"]
    count = conn.execute(
        "SELECT COUNT(*) FROM expenses WHERE user_id = ?", (user_id,)
    ).fetchone()[0]
    conn.close()
    assert count == 8


def test_all_categories_present(seeded_db):
    conn = db.get_db()
    categories = {r["category"] for r in conn.execute("SELECT category FROM expenses")}
    conn.close()
    assert categories == set(db.CATEGORIES)


def test_password_hashed(seeded_db):
    conn = db.get_db()
    password_hash = conn.execute("SELECT password_hash FROM users").fetchone()["password_hash"]
    conn.close()
    assert password_hash != "demo123"
    assert check_password_hash(password_hash, "demo123")


def test_duplicate_email_raises(seeded_db):
    conn = db.get_db()
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Someone", "demo@spendly.com", "x"),
        )
    conn.close()


def test_invalid_user_id_raises(seeded_db):
    conn = db.get_db()
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO expenses (user_id, amount, category, date) VALUES (?, ?, ?, ?)",
            (9999, 1.0, "Food", date.today().isoformat()),
        )
    conn.close()


def test_dates_format_current_month(seeded_db):
    today = date.today()
    conn = db.get_db()
    dates = [r["date"] for r in conn.execute("SELECT date FROM expenses")]
    conn.close()
    for value in dates:
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)
        parsed = date.fromisoformat(value)
        assert (parsed.year, parsed.month) == (today.year, today.month)
        assert parsed <= today


def test_amount_is_real(seeded_db):
    conn = db.get_db()
    types = {r[0] for r in conn.execute("SELECT typeof(amount) FROM expenses")}
    conn.close()
    assert types == {"real"}
