import sqlite3
import uuid
from datetime import datetime, timezone

from syllo_cli.config import APP_DIR, DB_PATH

# Each entry is one migration. Never edit an old entry after you've used it;
# add a new one at the end instead.
MIGRATIONS = [
    """
    CREATE TABLE projects (
        id          TEXT PRIMARY KEY,
        name        TEXT NOT NULL,
        description TEXT,
        created_at  TEXT NOT NULL,
        updated_at  TEXT NOT NULL,
        deleted_at  TEXT
    );

    CREATE UNIQUE INDEX idx_projects_name
        ON projects (name COLLATE NOCASE)
        WHERE deleted_at IS NULL;

    CREATE TABLE notes (
        id         TEXT PRIMARY KEY,
        project_id TEXT NOT NULL REFERENCES projects(id),
        content    TEXT NOT NULL,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        deleted_at TEXT
    );

    CREATE INDEX idx_notes_project ON notes (project_id, created_at);

    CREATE TABLE settings (
        key   TEXT PRIMARY KEY,
        value TEXT NOT NULL
    );
    """,
]


class DuplicateProjectError(Exception):
    """A project with this name already exists."""


def connect() -> sqlite3.Connection:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    _migrate(conn)
    return conn


def _migrate(conn: sqlite3.Connection) -> None:
    current = conn.execute("PRAGMA user_version").fetchone()[0]
    for version, sql in enumerate(MIGRATIONS, start=1):
        if version <= current:
            continue
        conn.executescript(
            f"BEGIN;\n{sql}\nPRAGMA user_version = {version};\nCOMMIT;"
        )


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _new_id() -> str:
    return str(uuid.uuid4())


# ---- settings ----

def get_setting(conn: sqlite3.Connection, key: str) -> str | None:
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else None


def set_setting(conn: sqlite3.Connection, key: str, value: str) -> None:
    with conn:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )


# ---- projects ----

def create_project(
    conn: sqlite3.Connection, name: str, description: str | None
) -> str:
    project_id = _new_id()
    now = _now()
    try:
        with conn:
            conn.execute(
                "INSERT INTO projects (id, name, description, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (project_id, name, description, now, now),
            )
    except sqlite3.IntegrityError:
        raise DuplicateProjectError(name) from None
    return project_id


def get_project(conn: sqlite3.Connection, project_id: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT id, name, description, created_at FROM projects "
        "WHERE id = ? AND deleted_at IS NULL",
        (project_id,),
    ).fetchone()


def get_project_by_name(conn: sqlite3.Connection, name: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT id, name, description, created_at FROM projects "
        "WHERE name = ? COLLATE NOCASE AND deleted_at IS NULL",
        (name,),
    ).fetchone()


def list_projects(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT id, name, description, created_at FROM projects "
        "WHERE deleted_at IS NULL ORDER BY name COLLATE NOCASE"
    ).fetchall()