# Spec Document

## 1. Overview

Replace the stub in `database/db.py` with a working SQLite implementation.

This step establishes the **data layer foundation** for the Spendly application.

All future features (authentication, profile, expense tracking) depend on this being correctly implemented.

---

## 2. Depends on

Nothing — this is the first step.

---

## 3. Routes

- No new routes
- Existing placeholder routes in `app.py` remain unchanged

---

## 4. Database Schema

---

### A. users

| Column | Type | Constraints |
| --- | --- | --- |
| id | INTEGER | Primary key, autoincrement |
| name | TEXT | Not null |
| email | TEXT | Unique, not null |
| password_hash | TEXT | Not null |
| created_at | TEXT | Default datetime('now') |

---

### B. expenses

| Column | Type | Constraints |
| --- | --- | --- |
| id | INTEGER | Primary key, autoincrement |
| user_id | INTEGER | Foreign key → users.id, not null |
| amount | REAL | Not null |
| category | TEXT | Not null |
| date | TEXT | Not null (YYYY-MM-DD format) |
| description | TEXT | Nullable |
| created_at | TEXT | Default datetime('now') |

---

## 5. Functions to Implement (`database/db.py`)

---

### A. `get_db()`

- Opens connection to `spendly.db` (or `expense_tracker.db`) in project root
- Sets:
    - `row_factory = sqlite3.Row`
    - `PRAGMA foreign_keys = ON`
- Returns the connection

---

### B. `init_db()`

- Creates both tables using `CREATE TABLE IF NOT EXISTS`
- Safe to call multiple times
- Ensures schema is ready before app usage

---

### C. `seed_db()`

- Checks if `users` table already contains data
    - If yes → return early (no duplication)
- Inserts one demo user:
    - name: Demo User
    - email: [demo@spendly.com](mailto:demo@spendly.com)
    - password: demo123 (hashed using `werkzeug`)
- Inserts **8 sample expenses**:
    - All linked to demo user
    - Cover multiple categories
    - Dates spread across current month
    - At least one expense per category

---

## 6. Changes to `app.py`

- Import:
    - `get_db`
    - `init_db`
    - `seed_db`
- Call `init_db()` and `seed_db()` inside `app.app_context()` on startup
- Ensure DB is ready before routes are used

---

## 7. Files to Change

- `database/db.py` → implement all functions
- `app.py` → add imports and startup calls

---

## 8. Files to Create

- None

---

## 9. Dependencies

- No new pip packages
- Use:
    - `sqlite3` (standard library)
    - `werkzeug.security` (already installed)

---

## 10. Categories (Fixed List)

Use exactly these values:

- Food
- Transport
- Bills
- Health
- Entertainment
- Shopping
- Other

---

## 11. Rules for Implementation

- No ORMs (no SQLAlchemy)
- Use **parameterized queries only**
- Never use string formatting in SQL
- Enable `PRAGMA foreign_keys = ON` on every connection
- Store `amount` as REAL (float), not INTEGER
- Hash passwords using:

    ```
    fromwerkzeug.securityimportgenerate_password_hash
    ```

- `seed_db()` must prevent duplicate inserts
- Dates must follow **YYYY-MM-DD format consistently**

---

## 12. Expected Behavior

- `get_db()` returns a working connection with:
    - dictionary-like row access
    - foreign key enforcement enabled
- `init_db()`:
    - creates tables safely
    - does not fail on repeated runs
- `seed_db()`:
    - inserts demo data only once
    - does not duplicate records on multiple runs
- Database enforces:
    - unique email constraint
    - valid foreign key relationships

---

## 13. Error Handling Expectations

- Inserting duplicate email → should fail (UNIQUE constraint)
- Inserting expense with invalid `user_id` → should fail (foreign key constraint)
- Invalid queries → should raise clear errors for debugging

---

## 14. Definition of Done

- [ ] Database file is created on app startup
- [ ] Both tables exist with correct schema and constraints
- [ ] Demo user exists with hashed password
- [ ] 8 sample expenses exist across categories
- [ ] No duplicate seed data on repeated runs
- [ ] App starts without errors
- [ ] Foreign key enforcement works
- [ ] All queries use parameterized SQL

---

## 15. Implementation Plan

### Step 1 — `database/db.py`

- Imports: `os`, `sqlite3`, `datetime.date`, `werkzeug.security.generate_password_hash`.
- `DB_PATH = os.path.join(<project root from __file__>, "expense_tracker.db")` — absolute, CWD-independent; this name is already in `.gitignore` (`spendly.db` is not).
- `CATEGORIES = ("Food", "Transport", "Bills", "Health", "Entertainment", "Shopping", "Other")`.
- `get_db()`: `sqlite3.connect(DB_PATH)`, `row_factory = sqlite3.Row`, `PRAGMA foreign_keys = ON`, return conn. Reads module-level `DB_PATH` at call time so tests can monkeypatch it.
- `init_db()`: `executescript` with `CREATE TABLE IF NOT EXISTS` for both tables, exactly per spec:
    - `users(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, created_at TEXT DEFAULT (datetime('now')))`
    - `expenses(id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id), amount REAL NOT NULL, category TEXT NOT NULL, date TEXT NOT NULL, description TEXT, created_at TEXT DEFAULT (datetime('now')))`
    - Commit; close in `try/finally`.
- `seed_db()`:
    1. `SELECT COUNT(*) FROM users` → return early if > 0.
    2. Insert demo user with `?` params: `("Demo User", "demo@spendly.com", generate_password_hash("demo123"))`; take `lastrowid`.
    3. Dates: days `[1, 3, 5, 8, 12, 15, 20, 25]` of the current month, each clamped to `min(day, today.day)` → always valid, never in the future, `.isoformat()` = YYYY-MM-DD.
    4. 8 rows covering all 7 categories (Food twice), float amounts, short descriptions; `executemany` with `?` placeholders; commit; close.

### Step 2 — `app.py`

- `from database.db import get_db, init_db, seed_db`
- Right after `app = Flask(__name__)`, at module level:

    ```python
    with app.app_context():
        init_db()
        seed_db()
    ```

- Module level so it also runs under `flask run`; both calls are idempotent, so the debug reloader's double import is harmless. No route changes; port 5001 untouched.

### Step 3 — Tests (addition beyond §8 "Files to Create: None")

CLAUDE.md requires subagent verification of test results, and no `tests/` exists, so add:

- `tests/conftest.py`: project root on `sys.path`; `temp_db` fixture monkeypatches `database.db.DB_PATH` to a `tmp_path` file; `seeded_db` fixture runs `init_db()` + `seed_db()`. Do **not** import `app` (it would seed the real DB at import).
- `tests/test_db.py`: tables exist; column schema via `PRAGMA table_info`; `row_factory is sqlite3.Row`; `PRAGMA foreign_keys` = 1; `init_db` idempotent; seed twice → 1 user / 8 expenses; all 8 linked to demo user; category set == `CATEGORIES`; password hashed and `check_password_hash` passes; duplicate email → `IntegrityError`; `user_id=9999` → `IntegrityError`; dates YYYY-MM-DD, current month, ≤ today; `typeof(amount) = 'real'`.

### Verification

1. `source .venv/bin/activate && pytest -v` — then a subagent verifies results (per CLAUDE.md).
2. `python app.py` starts on port 5001 with no errors; `expense_tracker.db` created in project root.
3. `sqlite3 expense_tracker.db`: `.schema`; users count = 1; expenses count = 8; 7 distinct categories; `password_hash` starts with `scrypt:`.
4. Restart app → counts unchanged. `curl localhost:5001/` → 200.
5. `git status` → DB file not listed (gitignored).

### Notes / risks

- Seeding skips if *any* user exists (per spec).
- No CHECK constraint on category (spec doesn't define one).
- `created_at` is UTC (`datetime('now')`).
